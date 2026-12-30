"""The files of a printed model (task 0871, point 8): 3MF, STL and the picture sheet, and reading them back. No Blender.

* **3MF** – the 3MF Consortium's core form (one ``<object>`` per piece with its ``name``) with the materials extension's
  ``m:colorgroup``: Bambu Studio reads a piece's colour from the object's ``pid`` / ``pindex`` and gives every
  different colour a filament of its own (its source, ``bbs_3mf.cpp``), PrusaSlicer and trimesh read the same file.
* **STL** – one binary file per piece, in mm, lying as it is printed.
* ``tidy`` – corners that a file's rounding makes one are one before it is written, and no triangle is left flat (task 0953).
* ``check`` – every triangle has area, every triangle's edge is met by exactly one other the opposite way (= closed, faces outwards), the size
  and the volume are the piece's own, and it lies inside the build space. Nothing is believed that was only written.
* ``picture`` – a plain shaded picture in NumPy (no graphics card), for the sheet (``core/pdf``).
"""

from __future__ import annotations

import io
import math
import os
import re
import struct
import zipfile
from xml.sax.saxutils import escape, quoteattr

import numpy as np

from .words import plural

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
MATERIAL = "http://schemas.microsoft.com/3dmanufacturing/material/2015/02"
DIGITS = 4                         # 0.1 micrometre


def hex_colour(c) -> str:
    """A linear or screen colour (0 … 1, taken as screen values) as #RRGGBB."""
    return "#" + "".join(f"{int(round(max(0.0, min(1.0, float(x))) * 255)):02X}" for x in tuple(c)[:3])


def screen(c) -> tuple:
    """Blender's linear colour as screen values."""
    return tuple(12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055 for x in (max(0.0, float(v)) for v in c[:3]))


def clean(s) -> str:
    """A text without what no file format takes (control characters, half characters)."""
    return re.sub(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff\ufffe\uffff]", "", str(s)).strip()


def sound(V, T) -> bool:
    """Is it still closed when its corners are rounded as an STL file rounds them (32 bits)?"""
    if not len(T):
        return False
    V = np.asarray(V, float)
    W = (V - V.min(0)).astype(np.float32)
    points, at = np.unique(W, axis=0, return_inverse=True)
    q = at.ravel()[np.asarray(T)]
    if np.any(_areas(points.astype(float), q) <= FLAT):
        return False
    return not open_edges(q)


FLAT = 1e-9                        # mm²: twice the area of a triangle whose corners lie on one line (0.1 µm steps give 1e-8)


def two_corners(q) -> np.ndarray:
    """Which triangles name one corner twice."""
    return (q[:, 0] == q[:, 1]) | (q[:, 1] == q[:, 2]) | (q[:, 2] == q[:, 0])


def _areas(V, q) -> np.ndarray:
    return np.linalg.norm(np.cross(V[q[:, 1]] - V[q[:, 0]], V[q[:, 2]] - V[q[:, 0]]), axis=1)


def _no_folds(q) -> np.ndarray:
    """Without the pairs that lie on each other back to back: what is left of a sliver whose corners came together."""
    if not len(q):
        return q
    s = np.sort(q, axis=1)
    odd = ((q[:, 0] < q[:, 1]).astype(int) + (q[:, 1] < q[:, 2]) + (q[:, 2] < q[:, 0])) == 2       # which way round
    _u, at, n = np.unique(s, axis=0, return_inverse=True, return_counts=True)
    at = at.ravel()
    if n.max() < 2:
        return q
    keep = np.ones(len(q), bool)
    for g in np.nonzero(n > 1)[0]:
        rows = np.nonzero(at == g)[0]
        a, b = rows[odd[rows]], rows[~odd[rows]]
        m = min(len(a), len(b))
        keep[a[:m]] = keep[b[:m]] = False
    return q[keep]


def tidy(V, T) -> tuple:
    """(V, T) as a file holds them: ``V`` is already rounded as that file rounds. Corners in one place become one, a triangle
    with two equal corners goes (its neighbours then share the edge: closed stays closed), and one whose three corners lie on
    a line gives its long edge up: the triangle beyond is cut in two there instead. The surface stays where it was."""
    V, T = np.asarray(V), np.asarray(T, np.int64)
    W, at = np.unique(V, axis=0, return_inverse=True)
    W = W.astype(float)
    q = at.ravel()[T]
    q = _no_folds(q[~two_corners(q)])
    flat = _areas(W, q) <= FLAT
    if flat.any() and not open_edges(q):
        _split_edges(W, q, flat)
        if np.any(_areas(W, q) <= FLAT):
            q = _one_corner(W, q)
    some, at = np.unique(q, return_inverse=True)
    return W[some], at.reshape(-1, 3)


def _one_corner(W, q):
    """Flat triangles that are left lie in a knot of corners a few nanometres apart: such a knot becomes one corner (task 1010).
    What came in stays when that would open the surface."""
    for _n in range(4):
        f = q[_areas(W, q) <= FLAT]
        if not len(f):
            break
        e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
        e = np.sort(e[np.linalg.norm(W[e[:, 0]] - W[e[:, 1]], axis=1) < 1e-4], axis=1)
        if not len(e):
            break
        to = np.arange(len(W))
        for a, b in e:
            to[to == to[b]] = to[a]
        r = to[q]
        r = _no_folds(r[~two_corners(r)])
        if open_edges(r):
            break
        q = r
        flat = _areas(W, q) <= FLAT
        if flat.any():
            _split_edges(W, q, flat)
    return q


def _split_edges(W, q, flat):
    """Peel a chain from the non-flat side. Flipping between two flat faces can cycle forever."""
    edge = {}

    def record(t):
        a, b, c = q[t].tolist()
        edge[a, b], edge[b, c], edge[c, a] = (t, c), (t, a), (t, b)

    for t in range(len(q)):
        record(t)
    todo, turned = np.flatnonzero(flat).tolist(), set()
    while todo:
        t = todo.pop()
        if not flat[t]:
            continue
        tri = q[t].tolist()
        long = max(range(3), key=lambda i: np.linalg.norm(W[tri[i]] - W[tri[(i + 1) % 3]]))
        a, b, mid = tri[long], tri[(long + 1) % 3], tri[(long + 2) % 3]
        n, far = edge.get((b, a), (None, None))
        if n is None or far == mid or (mid, far) in edge or (far, mid) in edge:
            continue
        pair = np.array([(a, far, mid), (far, b, mid)])
        still = _areas(W, pair) <= FLAT
        if flat[n]:
            # Two flat ones back to back on one long edge: cut the four corners the other way, once. Each then has its long
            # edge outside, where a real triangle can take it.
            if (a, b) in turned or (b, a) in turned or max(np.linalg.norm(W[far] - W[a]), np.linalg.norm(W[far] - W[b])) \
                    > np.linalg.norm(W[a] - W[b]):
                continue
            turned.add((a, b))
        elif still.any():
            continue
        del edge[a, b], edge[b, a]
        q[t], q[n] = pair
        flat[t], flat[n] = still
        record(t)
        record(n)
        todo += [x for x in (t, n) if flat[x]]
        # Both short sides now border a real triangle. Revisit their neighbours.
        for key in ((a, mid), (mid, b)):
            if key in edge:
                todo.append(edge[key][0])


def plain_name(s: str) -> str:
    """A name every file system takes."""
    s = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", s).strip(" .") or "piece"
    return ("_" + s if re.match(r"^(con|prn|aux|nul|com\d|lpt\d)(\.|$)", s, re.I) else s)[:80]


def write_3mf(path: str, pieces: list, title: str = "", dz: float = 0.0) -> None:
    """``pieces`` = [(name, V, T, colour)] in the bed's coordinates (mm)."""
    colours: list = []
    for _n, _v, _t, c in pieces:
        h = hex_colour(c)
        if h not in colours:
            colours.append(h)
    out = io.StringIO()
    w = out.write
    w('<?xml version="1.0" encoding="UTF-8"?>\n')
    w(f'<model unit="millimeter" xml:lang="en-US" xmlns="{CORE}" xmlns:m="{MATERIAL}">\n')
    w(f' <metadata name="Title">{escape(title)}</metadata>\n <metadata name="Application">Fresing Render</metadata>\n')
    w(' <resources>\n  <m:colorgroup id="1">\n')
    for h in colours:
        w(f'   <m:color color="{h}FF"/>\n')
    w("  </m:colorgroup>\n")
    items = []
    for i, (name, V, T, c) in enumerate(pieces, 2):
        V = np.asarray(V, float)
        lo, hi = V.min(0), V.max(0)
        mid = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
        w(f'  <object id="{i}" type="model" name={quoteattr(name)} pid="1" pindex="{colours.index(hex_colour(c))}">\n'
          "   <mesh>\n    <vertices>\n")
        local = V - mid
        digits = DIGITS
        V, faces = tidy(np.round(local, digits) + 0.0, T)
        # Rounding both sides of a narrow gap together can make a four-face edge.
        # Keep the original separation where 3MF allows it. STL has fixed precision.
        if len(V) < len(local) and (not len(faces) or open_edges(faces)):
            digits = 7
            V, faces = tidy(np.round(local, digits) + 0.0, T)
        T = faces
        w("".join('     <vertex x="%.*f" y="%.*f" z="%.*f"/>\n' % (digits, x, digits, y, digits, z)
                  for x, y, z in V.tolist()))
        w("    </vertices>\n    <triangles>\n")
        w("".join('     <triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(t) for t in np.asarray(T).tolist()))
        w("    </triangles>\n   </mesh>\n  </object>\n")
        items.append((i, mid))
    w(" </resources>\n <build>\n")
    for i, m in items:
        w(f'  <item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {m[0]:.4f} {m[1]:.4f} {m[2] + dz:.4f}"/>\n')
    w(" </build>\n</model>\n")
    tmp = path + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats'
                   '.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-'
                   'package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.'
                   '3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats'
                   '.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas'
                   '.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", out.getvalue())
    os.replace(tmp, path)


def read_3mf(path: str) -> list:
    """[(name, V, T, colour as #RRGGBBAA)] – our own reader, for the check (placed as the build section says)."""
    from xml.etree import ElementTree as ET
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("3D/3dmodel.model"))
    c, m = "{%s}" % CORE, "{%s}" % MATERIAL
    colours = [e.get("color") for e in root.iter(m + "color")]
    objects = {}
    for o in root.iter(c + "object"):
        V = np.array([(e.get("x"), e.get("y"), e.get("z")) for e in o.iter(c + "vertex")], float).reshape(-1, 3)
        T = np.array([(e.get("v1"), e.get("v2"), e.get("v3")) for e in o.iter(c + "triangle")], int)
        objects[o.get("id")] = (o.get("name"), V, T, colours[int(o.get("pindex"))])
    out = []
    for it in root.iter(c + "item"):
        name, V, T, col = objects[it.get("objectid")]
        M = np.array(it.get("transform").split(), float).reshape(4, 3)
        out.append((name, V @ M[:3] + M[3], T, col))
    _check_plate(out)
    return out


def _solid(V, T):
    import manifold3d as mf
    return mf.Manifold(mf.Mesh64(np.ascontiguousarray(V, float), np.asarray(T, np.uint64)))


def _check_plate(objects):
    """Two individually sound pieces can meet after placement and rounding."""
    bounds = sorted(((i, V.min(0), V.max(0)) for i, (_, V, _, _) in enumerate(objects) if len(V)),
                    key=lambda row: row[1][0])
    solids = {}
    for pos, (i, lo, hi) in enumerate(bounds):
        for index in range(pos + 1, len(bounds)):
            j, low, high = bounds[index]
            if low[0] > hi[0] + 1e-9:
                break
            if (hi < low - 1e-9).any() or (high < lo - 1e-9).any():
                continue
            for k in (i, j):
                if k not in solids:
                    solids[k] = _solid(*objects[k][1:3])
            if solids[i].min_gap(solids[j], 0.001) <= 1e-9 or not (solids[i] ^ solids[j]).is_empty():
                raise ValueError(f"{objects[i][0]} touches or overlaps {objects[j][0]} on the plate")


def _shells(V, T):
    """The gap test has several separate bodies. Check each one's direction and where it lies."""
    shells = _solid(V, T).decompose()
    if not shells:
        return "it is not a closed solid"
    for i, body in enumerate(shells):
        if body.volume() <= 0:
            return "a shell points inwards"
        for other in shells[:i]:
            if body.min_gap(other, 0.001) <= 1e-9:
                return "two shells touch"
            if not (body ^ other).is_empty():
                return "one shell lies inside another"
    return ""


def write_stl(path: str, V, T, name: str = "") -> None:
    V, T = tidy(np.asarray(V, np.float32), T)
    P = V[T]
    n = np.cross((P[:, 1] - P[:, 0]).astype(float), (P[:, 2] - P[:, 0]).astype(float))
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
    rec = np.zeros(len(T), dtype=[("n", "<f4", 3), ("p", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["p"] = n, P
    head = ("Fresing Render " + name).encode("ascii", "replace")[:80].ljust(80)
    with open(path, "wb") as fh:
        fh.write(head + struct.pack("<I", len(T)) + rec.tobytes())


def read_stl(path: str) -> tuple:
    with open(path, "rb") as fh:
        data = fh.read()
    n = struct.unpack("<I", data[80:84])[0]
    rec = np.frombuffer(data, dtype=[("n", "<f4", 3), ("p", "<f4", (3, 3)), ("a", "<u2")], offset=84, count=n)
    V, inv = np.unique(rec["p"].reshape(-1, 3), axis=0, return_inverse=True)
    return V.astype(float), inv.reshape(-1, 3)


def writes(V, T) -> bool:
    """Is it closed and without a flat triangle as the files will hold it?"""
    V = np.asarray(V, float)
    W, q = tidy((V - V.min(0)).astype(np.float32), T)
    return bool(len(q)) and not open_edges(q) and not np.any(_areas(W, q) <= FLAT)


def bad_edges(V, T) -> np.ndarray:
    """(n, 2, 3): the edges more or less than two triangles share once the corners are rounded as a file rounds them (two
    surfaces of one body that touch along a line)."""
    V = np.asarray(V, float)
    low = V.min(0)
    W, at = np.unique((V - low).astype(np.float32), axis=0, return_inverse=True)
    q = at.ravel()[np.asarray(T, np.int64)]
    q = q[~two_corners(q)]
    e = np.sort(np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 0]]]), axis=1)
    u, n = np.unique(e, axis=0, return_counts=True)
    return W.astype(float)[u[n != 2]] + low


def open_edges(T) -> int:
    """Edges without exactly one triangle in each direction."""
    T = np.asarray(T, np.int64)
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])]
    if not len(T):
        return 0
    f, t = np.concatenate([T[:, 0], T[:, 1], T[:, 2]]), np.concatenate([T[:, 1], T[:, 2], T[:, 0]])
    n = int(T.max()) + 1
    keys, counts = np.unique(np.minimum(f, t) * n + np.maximum(f, t), return_counts=True)
    forward = np.sort((f * n + t)[f < t])
    if np.array_equal(keys, forward):
        return int(np.count_nonzero(counts != 2))
    directions = np.bincount(np.searchsorted(keys, forward), minlength=len(keys))
    return int(np.count_nonzero((counts != 2) | (directions != 1)))


def volume(V, T) -> float:
    P = np.asarray(V, float)[np.asarray(T)]
    P = P - P.reshape(-1, 3).mean(0)
    return float(np.einsum("ij,ij->", P[:, 0], np.cross(P[:, 1], P[:, 2])) / 6.0)


def check(V, T, size, vol: float, space=None, slack: float = 0.02) -> str:
    """'' when a piece that was read back is right, else what is wrong with it."""
    if not len(T):
        return "it is empty"
    V, at = np.unique(np.asarray(V, float), axis=0, return_inverse=True)
    T = at.ravel()[np.asarray(T)]
    n = int(two_corners(T).sum())
    if n:
        return f"{plural(n, 'triangle')} with two corners in one place"
    n = int(np.count_nonzero(_areas(V, T) <= FLAT))
    if n:
        return plural(n, "flat triangle")
    n = open_edges(T)
    if n:
        return plural(n, "open edge")
    v = volume(V, T)
    if v <= 0:
        return "its faces point inwards"
    bad = _shells(V, T)
    if bad:
        return bad
    if abs(v - vol) > max(0.05, 0.002 * vol):
        return f"its volume is {v:.2f} mm³, not {vol:.2f}"
    s = V.max(0) - V.min(0)
    if np.abs(s - np.asarray(size)).max() > slack:
        return "its size is not right"
    if space is not None and (V.min(0).min() < -slack or (V.max(0) > np.asarray(space) + slack).any()):
        return "it sticks out of the build space"
    return ""


# ---- pictures ------------------------------------------------------------------------------------------------------

LIGHT = np.array([0.35, -0.55, 0.76])
VIEW = (-1.0, -1.35, 0.85)


def looking(view=VIEW, up=(0.0, 0.0, 1.0)) -> np.ndarray:
    """Rows = right, up, towards the eye."""
    e = np.asarray(view, float) / np.linalg.norm(view)
    r = np.cross(up, e)
    if np.linalg.norm(r) < 1e-6:
        r = np.array([1.0, 0, 0])
    r /= np.linalg.norm(r)
    return np.stack([r, np.cross(e, r), e])


def picture(meshes: list, w: int = 480, h: int = 360, view=VIEW, ss: int = 2, ground=(1.0, 1.0, 1.0), box=None) -> np.ndarray:
    """``meshes`` = [(V, T, colour)] → (h, w, 3) uint8, top row first. Dots so close together that no gap shows."""
    W, H = w * ss, h * ss
    R = looking(view)
    img = np.empty((H * W, 3), np.float32)
    img[:] = ground
    deep = np.full(H * W, -np.inf, np.float32)
    meshes = [(np.asarray(V, float) @ R.T, np.asarray(T), np.asarray(c, float)[:3]) for V, T, c in meshes if len(T)]
    if not meshes:
        return (img.reshape(H, W, 3)[::ss, ::ss] * 255).astype(np.uint8)
    if box is None:
        lo = np.min([V.min(0) for V, _t, _c in meshes], 0)
        hi = np.max([V.max(0) for V, _t, _c in meshes], 0)
    else:
        q = np.array([[x, y, z] for x in (box[0][0], box[1][0]) for y in (box[0][1], box[1][1])
                      for z in (box[0][2], box[1][2])]) @ R.T
        lo, hi = q.min(0), q.max(0)
    s = 0.94 * min(W / max(hi[0] - lo[0], 1e-9), H / max(hi[1] - lo[1], 1e-9))
    mid = (lo + hi) / 2
    light = R @ (LIGHT / np.linalg.norm(LIGHT))
    for V, T, col in meshes:
        P = V[T]
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        A = np.linalg.norm(n, axis=1)
        keep = (n[:, 2] > 0) & (A > 1e-12)
        P, n, A = P[keep], n[keep] / A[keep, None], A[keep] / 2 * s * s
        if not len(P):
            continue
        shade = 0.38 + 0.52 * np.clip(n @ light, 0, 1) + 0.16 * np.clip(n[:, 2], 0, 1)
        c3 = np.clip(shade[:, None] * (0.12 + 0.88 * col[None]), 0, 1).astype(np.float32)
        Q = np.stack([(P[:, :, 0] - mid[0]) * s + W / 2, (P[:, :, 1] - mid[1]) * s + H / 2, P[:, :, 2] * s], 2)
        long = np.sqrt(((Q - np.roll(Q, 1, axis=1))[:, :, :2] ** 2).sum(2)).max(1)
        k = np.maximum(1, np.ceil(long / 0.8)).astype(int)
        size = np.ceil(np.log2(k)).astype(int)
        for t in np.nonzero(size > 5)[0]:                      # big ones: one by one, over their own box
            _fill(img, deep, W, H, Q[t], c3[t])
        for step in np.unique(size[size <= 5]):
            m = 2 ** int(step)
            rows = np.nonzero(size == step)[0]
            i, j = np.meshgrid(np.arange(m + 1), np.arange(m + 1))
            ok = i + j <= m
            a, b = (i[ok] / m).astype(np.float32), (j[ok] / m).astype(np.float32)
            lot = max(1, int(3e6 // len(a)))
            for r in range(0, len(rows), lot):
                g = rows[r:r + lot]
                q = (Q[g, None, 0] * (1 - a - b)[None, :, None] + Q[g, None, 1] * a[None, :, None]
                     + Q[g, None, 2] * b[None, :, None]).reshape(-1, 3)
                x, y = q[:, 0].astype(int), q[:, 1].astype(int)
                ins = (x >= 0) & (x < W) & (y >= 0) & (y < H)
                at = (H - 1 - y[ins]) * W + x[ins]
                z = q[ins, 2].astype(np.float32)
                who = np.repeat(g, len(a))[ins]
                order = np.argsort(z, kind="stable")
                at, z, who = at[order], z[order], who[order]
                win = z >= deep[at]
                at, z, who = at[win], z[win], who[win]
                deep[at] = z                                  # sorted: the nearest is written last
                img[at] = c3[who]
    D = deep.reshape(H, W)
    edge = np.zeros((H, W), bool)                              # a thin dark line where the depth jumps
    jump = 1.6 * ss + 4
    with np.errstate(invalid="ignore"):
        edge[:, 1:] |= np.abs(np.nan_to_num(D[:, 1:] - D[:, :-1], nan=0, posinf=1e9, neginf=1e9)) > jump
        edge[1:] |= np.abs(np.nan_to_num(D[1:] - D[:-1], nan=0, posinf=1e9, neginf=1e9)) > jump
    pic = img.reshape(H, W, 3)
    pic[edge] *= 0.45
    pic = pic[:H // ss * ss, :W // ss * ss].reshape(h, ss, w, ss, 3).mean((1, 3))
    return (np.clip(pic, 0, 1) * 255 + 0.5).astype(np.uint8)


def _fill(img, deep, W: int, H: int, q, colour) -> None:
    x0, x1 = max(0, int(q[:, 0].min())), min(W - 1, int(q[:, 0].max()) + 1)
    y0, y1 = max(0, int(q[:, 1].min())), min(H - 1, int(q[:, 1].max()) + 1)
    if x1 < x0 or y1 < y0:
        return
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = q.tolist()
    den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(den) < 1e-9:
        return
    x, y = np.arange(x0, x1 + 1) + 0.5, (np.arange(y0, y1 + 1) + 0.5)[:, None]
    u = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / den
    v = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / den
    e = -0.5 / max(1.0, math.sqrt(abs(den)))                   # half a dot over the edge: no gap between neighbours
    z = u * az + v * bz + (1 - u - v) * cz
    D = deep.reshape(H, W)[H - 1 - y1:H - y0, x0:x1 + 1][::-1]
    win = (u >= e) & (v >= e) & (u + v <= 1 - e) & (z > D)
    D[win] = z[win]
    img.reshape(H, W, 3)[H - 1 - y1:H - y0, x0:x1 + 1][::-1][win] = colour


def write_png(path: str, img) -> None:
    from .lifting_pictures import png_bytes
    a = np.ones(img.shape[:2] + (4,))
    a[..., :3] = img / 255.0
    with open(path, "wb") as fh:
        fh.write(png_bytes(a[::-1]))
