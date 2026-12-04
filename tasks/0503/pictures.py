"""Study 0503 – a small picture of every piece of gear, rendered in the app from the app's own shapes.

``shape(kind, node)``     – the mesh (G1's ``core/lifting_shapes``; a simple stand-in made of G1's ``tube`` / ``box`` /
                            ``cyl`` where G1 has no shape yet – listed in ``STAND_INS``), its colour and a key that
                            changes where the picture changes (quad set, D / bow shackle, hook kind, chain / lever hoist,
                            spreader padeyes, round sling WLL colour, lift point kind).
``render(mesh, rgb, px)`` – drawn off-screen with ``gpu`` (flat shading, two lights, 4 x 4 samples per pixel, a thin dark
                            rim so it reads on Blender's dark and light themes), transparent background → (px, px, 4).
``icon(kind, node)``      – a ``bpy.utils.previews`` picture for ``UILayout.template_icon`` (made once per key).
``own_item(path)``        – the user's own item from its model file (STEP via OpenCascade, or OBJ) → a mesh.

Needs a window (``gpu`` off-screen drawing); in Blender as a module or ``--background`` there is no picture – the node
then shows its kind's icon (``FALLBACK``)."""
from __future__ import annotations

import hashlib
import math
import os
import time

import numpy as np

import topdown as TD

SH = None            # core/lifting_shapes


def shapes():
    global SH
    if SH is None:
        import importlib
        base = TD._ls().__name__.rsplit(".", 1)[0]
        SH = importlib.import_module(base + ".lifting_shapes")
    return SH


STEEL = (0.70, 0.72, 0.75)
DARK_STEEL = (0.50, 0.52, 0.56)
YELLOW = (0.93, 0.70, 0.12)
HOIST = (0.86, 0.42, 0.12)
SLING = {1: (0.55, 0.30, 0.75), 2: (0.25, 0.65, 0.30), 3: (0.93, 0.80, 0.15), 4: (0.60, 0.60, 0.62),
         5: (0.85, 0.20, 0.18), 6: (0.50, 0.32, 0.18), 8: (0.20, 0.40, 0.85), 10: (0.95, 0.50, 0.10)}  # EN 1492-2
STAND_INS = {        # kinds without a G1 shape: the stand-in here, and what G1 / G2 should add
    "crane_hook": "crane hook block (sheave block + hook)", "fixed_point": "beam with a padeye",
    "swivel": "in-line swivel (two eyes + body)", "wire": "wire rope leg with thimble eyes",
    "round_sling": "round sling (flat endless loop)", "spreader": "spreader beam with top and bottom padeyes",
    "lift_point": "welded padeye on a plate", "group": "a saved set (quad set with four short legs)",
}
FALLBACK = {"crane_hook": "CON_CHILDOF", "hoist_hook": "CON_CHILDOF", "fixed_point": "PINNED", "master_link": "LINKED",
            "quad_set": "LINKED", "shackle": "LINKED", "hook": "CON_CHILDOF", "swivel": "LOOP_BACK", "chain": "LINKED",
            "wire": "CURVE_PATH", "round_sling": "MESH_TORUS", "spreader": "MESH_PLANE", "hoist": "CON_CHILDOF",
            "lift_point": "DOT", "group": "NODETREE"}


def _join(*m):
    return shapes().join(*m)


def _mv(m, M):
    return m.moved(M)


def _T(x=0.0, y=0.0, z=0.0):
    M = np.eye(4)
    M[:3, 3] = (x, y, z)
    return M


def _rz(a, at=(0, 0, 0)):
    return shapes().rot((0, 0, 1), a, at)


def _rx(a, at=(0, 0, 0)):
    return shapes().rot((1, 0, 0), a, at)


def _sling_colour(wll):
    k = min(SLING, key=lambda w: abs(w - float(wll or 2)))
    return SLING[k]


def _hoist_kind(node):
    ref = str((node or {}).get("ref", "")) + str((node or {}).get("hoist_kind", ""))
    return "lever_hoist" if ("LH" in ref or "lever" in ref) else "chain_hoist"


def key_of(kind: str, node: dict | None = None) -> str:
    n = node or {}
    if n.get("model"):
        return "own/" + str(n["model"])            # (G2: the file's content hash, ``own_key``)
    if kind == "shackle":
        return f"shackle/{n.get('style', 'bow')}"
    if kind == "hook":
        return "hook/" + ("eye" if str(n.get("style", "")).startswith("eye") else "clevis")
    if kind == "hoist":
        return "hoist/" + _hoist_kind(n)
    if kind == "spreader":
        b = n.get("bottom")
        return f"spreader/{len(b) if isinstance(b, list) and b else 4}"
    if kind == "round_sling":
        return f"round_sling/{min(SLING, key=lambda w: abs(w - float(n.get('wll') or 2)))}"
    if kind == "lift_point":
        return "lift_point/" + str(n.get("style", "padeye"))
    if kind == "master_link":
        return "master_link"
    return kind


def shape(kind: str, node: dict | None = None):
    """(mesh, colour) of one piece at a usual size (its own frame, m, z up)."""
    S = shapes()
    n = node or {}
    if kind == "shackle":
        return S.shackle_of(float(n.get("wll") or 4.75), "d" if n.get("style") == "d" else "bow",
                            "screw" if n.get("pin") == "screw" else "safety"), STEEL
    if kind == "master_link":
        return S.master_link(0.016, 0.100, 0.056), STEEL
    if kind == "quad_set":
        return S.quad_set(0.019, 0.100, 0.056, 0.014, 0.060, 0.032), STEEL
    if kind == "hook":
        style = "eye_latch" if str(n.get("style", "")).startswith("eye") else "clevis_self_locking"
        return S.hook(0.022, True, style), STEEL
    if kind == "hoist_hook":
        return S.hook(0.022, True, "eye_latch"), YELLOW
    if kind == "hoist":
        k = _hoist_kind(n)
        body = S.hoist(0.60 if k == "chain_hoist" else 0.38, 3.0, k)
        out = body.points["out"]
        ch = [S.chain_link(0.008).moved(M) for M in S.chain_along(out, out + np.array([0, 0, -0.16]), 0.008)]
        hk = S.hook(0.018, True, "eye_latch").moved(_T(*(out + np.array([0, 0, -0.16 - 3.25 * 0.018]))))
        return _join(body, *ch, hk).moved(_rz(math.radians(65))), HOIST
    if kind == "chain":
        d = 0.010
        links = [S.chain_link(d).moved(M) for M in S.chain_along((0, 0, 0), (0, 0, -0.15), d)]
        return _join(*links), DARK_STEEL
    if kind == "wire":
        r = 0.008
        eye_t = [(0.035 * math.sin(t), 0.0, 0.045 + 0.035 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 25)[:-1]]
        eye_b = [(x, y, -0.33 - z) for x, y, z in eye_t]
        rope = S.tube([(0, 0, 0.012), (0, 0, -0.342)], r, n=10)
        sleeve = [S.cyl((0, 0, -0.005), (0, 0, -0.04), r * 1.8), S.cyl((0, 0, -0.29), (0, 0, -0.325), r * 1.8)]
        return _join(S.tube(eye_t, r, closed=True), S.tube(eye_b, r, closed=True), rope, *sleeve), DARK_STEEL
    if kind == "round_sling":
        loop = S.stadium(0.30, 0.012, 0.030, n_arc=12, n=10)
        M = np.diag([1.0, 0.45, 1.0, 1.0])       # flattened: a round sling lies as a flat band
        return loop.moved(M), _sling_colour(n.get("wll"))
    if kind == "swivel":
        top = S.stadium(0.05, 0.03, 0.012).moved(_T(0, 0, 0.06))
        bot = S.stadium(0.05, 0.03, 0.012).moved(_rz(math.pi / 2, (0, 0, -0.06)))
        body = S.cyl((0, 0, 0.028), (0, 0, -0.028), 0.024, n=20)
        return _join(top, bot, body), STEEL
    if kind == "crane_hook":
        block = S.box((0, 0, 0.22), (0.20, 0.10, 0.22))
        cheeks = [S.cyl((0, -0.055, 0.25), (0, 0.055, 0.25), 0.085, n=24)]
        shank = S.cyl((0, 0, 0.11), (0, 0, 0.03), 0.022)
        hk = S.hook(0.040, True, "clevis_self_locking").moved(_T(0, 0, -0.10))
        return _join(block, *cheeks, shank, hk), YELLOW
    if kind == "fixed_point":
        beam = [S.box((0, 0, 0.09), (0.40, 0.12, 0.016)), S.box((0, 0, 0.0), (0.40, 0.012, 0.18)),
                S.box((0, 0, -0.09), (0.40, 0.12, 0.016))]
        lug = S.box((0, 0, -0.14), (0.08, 0.016, 0.09))
        ring = S.tube([(0.03 * math.cos(t), 0.0, -0.15 + 0.03 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]],
                      0.006, closed=True)
        return _join(*beam, lug, ring), DARK_STEEL
    if kind == "spreader":
        b = n.get("bottom")
        k = len(b) if isinstance(b, list) and b else 4
        L = 0.9
        parts = [S.box((0, 0, 0), (L, 0.07, 0.10))]
        for s in (-1, 1):                         # two top padeyes
            parts.append(S.box((s * 0.25, 0, 0.08), (0.06, 0.012, 0.07)))
        xs = np.linspace(-L / 2 + 0.06, L / 2 - 0.06, k) if k > 1 else [0.0]
        for x in xs:                              # the bottom padeyes
            parts.append(S.box((x, 0, -0.08), (0.05, 0.012, 0.06)))
        return _join(*parts), YELLOW
    if kind == "lift_point":
        style = n.get("style", "padeye")
        if style == "eye_bolt":
            return S.eye_bolt(0.020), STEEL
        if style == "swivel":
            return S.swivel_point(0.020), STEEL
        plate = S.box((0, 0, -0.01), (0.16, 0.10, 0.02))
        pad = S.box((0, 0, 0.04), (0.08, 0.016, 0.08))
        ring = S.tube([(0.032 * math.cos(t), 0.0, 0.085 + 0.032 * math.sin(t)) for t in np.linspace(0, math.pi, 13)],
                      0.016 / 2, n=8)
        boss = S.cyl((0, -0.014, 0.06), (0, 0.014, 0.06), 0.022, n=20)
        return _join(plate, pad, ring, boss), DARK_STEEL
    if kind == "group":
        q = S.quad_set(0.019, 0.100, 0.056, 0.014, 0.060, 0.032)
        legs = []
        for x in (-0.03, -0.01, 0.01, 0.03):
            for M in S.chain_along((x, 0, -0.11), (x * 3.5, 0, -0.26), 0.006):
                legs.append(S.chain_link(0.006).moved(M))
        return _join(q, *legs), STEEL
    raise KeyError(kind)


# --------------------------------------------------------------------------------------------------------------------
# drawing

YAW, PITCH = math.radians(28), math.radians(14)


def _view(V):
    """Item frame (z up) → picture frame: x right, y up, z towards the eye (a 3/4 view from the front, a little above)."""
    cy, sy, cp, sp = math.cos(YAW), math.sin(YAW), math.cos(PITCH), math.sin(PITCH)
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    x1, y1 = cy * x + sy * y, -sy * x + cy * y        # turn about z
    sx, sz_up, depth = x1, cp * z - sp * y1, sp * z + cp * y1
    return np.stack([sx, sz_up, -depth], axis=1)      # eye looks down -z


def _shaded(mesh, rgb):
    """Flat-shaded triangles: positions (3n, 3) in the picture frame and colours (3n, 4)."""
    V = _view(np.asarray(mesh.verts, float))
    T = np.asarray(mesh.tris)
    P = V[T]                                          # (m, 3, 3)
    nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
    nrm *= np.where(nrm[:, 2:3] < 0, -1.0, 1.0)       # faces turned either way (G1's meshes): light the side we see
    L1 = np.array([-0.45, 0.65, 0.62])
    L1 /= np.linalg.norm(L1)
    L2 = np.array([0.7, -0.2, 0.68])
    L2 /= np.linalg.norm(L2)
    H = L1 + np.array([0, 0, 1.0])
    H /= np.linalg.norm(H)
    lam = 0.30 + 0.62 * np.clip(nrm @ L1, 0, 1) + 0.22 * np.clip(nrm @ L2, 0, 1)
    spec = 0.35 * np.clip(nrm @ H, 0, 1) ** 24
    base = np.asarray(rgb, float)
    col = np.clip(base[None, :] * lam[:, None] + spec[:, None], 0, 1)
    C = np.concatenate([np.repeat(col, 3, axis=0), np.ones((len(col) * 3, 1))], axis=1)
    return P.reshape(-1, 3), C


def render(mesh, rgb, px: int = 128, ss: int = 4) -> np.ndarray:
    """The piece drawn off-screen: (px, px, 4) float RGBA, rows bottom to top (Blender's order), transparent around."""
    import gpu
    from gpu_extras.batch import batch_for_shader
    pos, col = _shaded(mesh, rgb)
    lo, hi = pos.min(axis=0), pos.max(axis=0)
    c = (lo + hi) / 2
    half = max(hi[0] - lo[0], hi[1] - lo[1]) / 2 * 1.12 + 1e-6
    W = px * ss
    off = gpu.types.GPUOffScreen(W, W)
    shader = gpu.shader.from_builtin("SMOOTH_COLOR")
    batch = batch_for_shader(shader, "TRIS", {"pos": pos.astype(np.float32), "color": col.astype(np.float32)})
    with off.bind():
        fb = gpu.state.active_framebuffer_get()
        fb.clear(color=(0.0, 0.0, 0.0, 0.0), depth=1.0)
        gpu.state.depth_test_set("LESS_EQUAL")
        gpu.state.depth_mask_set(True)
        dz = max(hi[2] - lo[2], 1e-3)
        proj = np.array([[1 / half, 0, 0, -c[0] / half], [0, 1 / half, 0, -c[1] / half],
                         [0, 0, -2 / (dz * 1.2), -(-c[2] * 2 / (dz * 1.2))], [0, 0, 0, 1]])
        from mathutils import Matrix
        with gpu.matrix.push_pop():
            gpu.matrix.load_matrix(Matrix.Identity(4))
            gpu.matrix.load_projection_matrix(Matrix(proj.tolist()))
            batch.draw(shader)
        buf = fb.read_color(0, 0, W, W, 4, 0, "FLOAT")
        gpu.state.depth_test_set("NONE")
        gpu.state.depth_mask_set(False)
    off.free()
    img = np.array(np.asarray(buf), np.float32).reshape(W, W, 4)     # (to_list(): 70 ms more a picture)
    return _finish(img, ss)


def _finish(img, ss):
    """Down to the picture's size (premultiplied box filter) and a thin dark rim round the shape."""
    W = img.shape[0]
    px = W // ss
    a = img[..., 3:4]
    pre = img[..., :3] * a
    pre = pre.reshape(px, ss, px, ss, 3).mean(axis=(1, 3))
    a = a.reshape(px, ss, px, ss, 1).mean(axis=(1, 3))
    rgb = np.where(a > 1e-6, pre / np.maximum(a, 1e-6), 0)
    rim = a.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        rim = np.maximum(rim, np.roll(np.roll(a, dy, 0), dx, 1))
    edge = np.clip(rim - a, 0, 1) * 0.85
    out_a = a + edge * (1 - a)
    rim_c = np.array([0.08, 0.08, 0.09])
    out_rgb = np.where(out_a > 1e-6, (rgb * a + rim_c * edge * (1 - a)) / np.maximum(out_a, 1e-6), 0)
    return np.concatenate([out_rgb, out_a], axis=2).astype(np.float32)


# --------------------------------------------------------------------------------------------------------------------
# icons for the nodes

_P = {"coll": None, "times": {}}


def coll():
    import bpy.utils.previews
    if _P["coll"] is None:
        _P["coll"] = bpy.utils.previews.new()
    return _P["coll"]


def put(name: str, img: np.ndarray):
    """A preview (big picture + 32 px icon) from an RGBA float picture, without a file."""
    c = coll()
    p = c.get(name) or c.new(name)
    px = img.shape[0]
    p.image_size = (px, px)
    p.image_pixels_float.foreach_set(img.ravel())
    s = max(1, px // 32)
    small = img[: (px // s) * s, : (px // s) * s].reshape(px // s, s, px // s, s, 4).mean(axis=(1, 3))
    p.icon_size = (small.shape[0], small.shape[1])
    p.icon_pixels_float.foreach_set(small.astype(np.float32).ravel())
    return p.icon_id


def icon(kind: str, node: dict | None = None, px: int = 128) -> int:
    """The icon id of a piece's picture (made once per key); 0 when it cannot be drawn here."""
    k = key_of(kind, node)
    c = coll()
    if k in c:
        return c[k].icon_id
    try:
        t0 = time.perf_counter()
        if (node or {}).get("model"):
            m, rgb = own_item(node["model"]), YELLOW
        else:
            m, rgb = shape(kind, node)
        img = render(m, rgb, px)
        _P["times"][k] = (time.perf_counter() - t0, m.triangles)
        _P.setdefault("pix", {})[k] = img
        return put(k, img)
    except Exception as exc:  # noqa: BLE001 – no picture: the node shows its icon
        _P["times"][k] = ("failed", str(exc))
        return 0


def texture(kind: str, node: dict | None = None):
    """The same picture as a GPU texture (made once per key) – for pictures drawn by the canvas's own draw handler."""
    import gpu
    k = key_of(kind, node)
    tex = _P.setdefault("tex", {})
    if k in tex:
        return tex[k]
    if not icon(kind, node):
        tex[k] = None
        return None
    img = _P["pix"][k]
    buf = gpu.types.Buffer("FLOAT", img.size, np.ascontiguousarray(img[::-1], dtype=np.float32).ravel())
    tex[k] = gpu.types.GPUTexture((img.shape[1], img.shape[0]), format="RGBA16F", data=buf)
    return tex[k]


ALL_KEYS = [("crane_hook", {}), ("hoist_hook", {}), ("fixed_point", {}), ("master_link", {}), ("quad_set", {}),
            ("shackle", {"style": "bow"}), ("shackle", {"style": "d", "pin": "screw"}),
            ("hook", {"style": "clevis_self_locking"}), ("hook", {"style": "eye_latch"}), ("swivel", {}),
            ("chain", {}), ("wire", {}), ("round_sling", {"wll": 1}), ("round_sling", {"wll": 2}),
            ("round_sling", {"wll": 5}), ("spreader", {"bottom": [0, 0]}), ("spreader", {"bottom": [0, 0, 0, 0]}),
            ("hoist", {"ref": "builtin:CH-5"}), ("hoist", {"ref": "builtin:LH-3"}), ("lift_point", {}),
            ("lift_point", {"style": "eye_bolt"}), ("lift_point", {"style": "swivel"}), ("group", {})]


# --------------------------------------------------------------------------------------------------------------------
# the user's own items

def own_item(path: str, deflection: float = 0.002):
    """The mesh of an own item's model: STEP (OpenCascade, in the app's own wheel) or OBJ. Units: STEP in mm → m."""
    S = shapes()
    ext = os.path.splitext(path)[1].lower()
    if ext == ".obj":
        V, F = [], []
        for line in open(path, encoding="utf-8", errors="replace"):
            if line.startswith("v "):
                V.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("f "):
                F.append([int(x.split("/")[0]) - 1 for x in line.split()[1:]])
        return S._mesh(V, F)
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPControl import STEPControl_Reader
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS
    r = STEPControl_Reader()
    if r.ReadFile(path) != IFSelect_RetDone:
        raise ValueError(f"cannot read {path}")
    r.TransferRoots()
    shp = r.OneShape()
    BRepMesh_IncrementalMesh(shp, deflection * 1000.0, False, 0.5, True)
    V, T, off = [], [], 0
    ex = TopExp_Explorer(shp, TopAbs_FACE)
    while ex.More():
        f = (TopoDS.Face_s if hasattr(TopoDS, 'Face_s') else TopoDS.Face)(ex.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(f, loc)
        if tri is not None:
            tr = loc.Transformation()
            for i in range(1, tri.NbNodes() + 1):
                p = tri.Node(i).Transformed(tr)
                V.append((p.X() / 1000.0, p.Y() / 1000.0, p.Z() / 1000.0))
            rev = f.Orientation() == TopAbs_REVERSED
            for i in range(1, tri.NbTriangles() + 1):
                a, b, c = tri.Triangle(i).Get()
                T.append((off + a - 1, off + c - 1, off + b - 1) if rev else (off + a - 1, off + b - 1, off + c - 1))
            off += tri.NbNodes()
        ex.Next()
    m = S.Mesh(np.asarray(V, float), np.asarray(T, np.int64))
    return m


def own_key(path: str) -> str:
    """A cache key of an own item's picture: its file's content (a changed model gets a new picture)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return "own/" + h.hexdigest()[:16]
