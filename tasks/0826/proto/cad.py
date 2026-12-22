"""Way B: the bodies as CAD surfaces (OpenCascade) – B-spline faces, cut to each other, edges rounded, panels cut and their
edges rounded as a designer would. The rest (lamps, wheels, glass looks) is the same kit. Prototype, task 0826."""
import math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")))
from OCP.gp import gp_Pnt, gp_Vec, gp_Dir
from OCP.collections import Array2_gp_Pnt
from OCP.GeomAPI import GeomAPI_PointsToBSplineSurface
from OCP.GeomAbs import GeomAbs_C2
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire, BRepBuilderAPI_MakeEdge
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_SOLID, TopAbs_REVERSED
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepLib import BRepLib_ToolTriangulatedShape
from OCP.TopLoc import TopLoc_Location
from OCP.GC import GC_MakeArcOfCircle
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from fresing_render.demo_model import geom as G
import kit

LOG = {"cut": 0, "cut_fell_back": 0, "fillet": 0, "fillet_failed": 0, "seconds": 0.0, "why": []}


# ------------------------------------------------------------------------------------- outlines that know their arcs
class Out(np.ndarray):
    segs = None


def rounded(pts, r, seg=6):
    P = _rounded(pts, r, seg)
    o = np.asarray(P).view(Out)
    q = [np.asarray(p[:2], float) for p in pts]; n = len(q); rs = [r] * n if np.isscalar(r) else list(r); segs = []
    for i, p in enumerate(q):
        a, b = q[i - 1] - p, q[(i + 1) % n] - p
        la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb
        ang = math.acos(np.clip(a @ b, -1, 1))
        if rs[i] <= 0 or ang > math.pi - 1e-3:
            segs.append((p,)); continue
        d = min(rs[i] / math.tan(ang / 2), .49 * la, .49 * lb); rr = d * math.tan(ang / 2)
        c = p + (a + b) / np.linalg.norm(a + b) * rr / math.sin(ang / 2)
        m = c + (p - c) / np.linalg.norm(p - c) * rr
        segs.append((p + a * d, m, p + b * d))
    o.segs = segs
    return o


def cutter(outline, frame, w0, w1):
    f = _cutter(outline, frame, w0, w1)
    f.cad = [(outline, frame, w0, w1, 1)]
    return f


def both(outline, frame, w0, w1):
    f = _both(outline, frame, w0, w1)
    f.cad = [(outline, frame, w0, w1, 1), (outline, frame, w0, w1, -1)]
    return f


_rounded, _cutter, _both = kit.rounded, kit.cutter, kit.both


def patch(mod):
    """The vehicle's own recipe, with outlines and cutters a CAD kernel can use."""
    for m in (kit, mod):
        m.rounded, m.cutter, m.both = rounded, cutter, both


def specs(c):
    """The outlines behind a cutter, also behind one that adds its own mirror image."""
    if hasattr(c, "cad"): return c.cad
    for q in list(c.__defaults__ or ()) + [x.cell_contents for x in (c.__closure__ or ())]:
        if hasattr(q, "cad"): return q.cad + [(o, f, a, b, -m) for o, f, a, b, m in q.cad]
    raise ValueError("no outline")


def arcs(P):
    """Points of an outline -> corners and true arcs (runs of points on one circle)."""
    P = [p for i, p in enumerate(P) if np.linalg.norm(p - P[i - 1]) > 1e-6]
    n, i, out = len(P), 0, []
    while i < n:
        j = i
        if i + 3 < n:
            a, b, c = P[i], P[i + 1], P[i + 2]
            d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
            if abs(d) > 1e-7:
                q = [v @ v for v in (a, b, c)]
                m = np.array([q[0] * (b[1] - c[1]) + q[1] * (c[1] - a[1]) + q[2] * (a[1] - b[1]), q[0] * (c[0] - b[0]) + q[1] * (a[0] - c[0]) + q[2] * (b[0] - a[0])]) / d
                r = np.linalg.norm(a - m); st = np.linalg.norm(b - a)
                j = i + 2
                while j + 1 < n and abs(np.linalg.norm(P[j + 1] - m) - r) < 1e-5 and np.linalg.norm(P[j + 1] - P[j]) < 2.5 * st: j += 1
                if j - i < 3 or r > 5: j = i
        out.append((P[i], P[(i + j) // 2], P[j]) if j > i else (P[i],)); i = j + 1
    return out


def tool(spec):
    """One outline as a CAD solid (lines and true arcs)."""
    o, frame, w0, w1, mir = spec
    frame = np.asarray(frame)

    def P(u, w=w0):
        p = frame @ np.array([u[0], u[1], w])
        return gp_Pnt(float(p[0]), float(p[1] * mir), float(p[2]))
    w = BRepBuilderAPI_MakeWire()
    segs = getattr(o, "segs", None) or arcs(np.asarray(o))
    end = lambda s: s[-1]
    for i, s in enumerate(segs):
        prev = end(segs[i - 1])
        if np.linalg.norm(prev - s[0]) > 1e-6:
            w.Add(BRepBuilderAPI_MakeEdge(P(prev), P(s[0])).Edge())
        if len(s) == 3:
            w.Add(BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(P(s[0]), P(s[1]), P(s[2])).Value()).Edge())
    d = frame @ np.array([0, 0, w1 - w0])
    return BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(w.Wire(), True).Face(), gp_Vec(float(d[0]), float(d[1] * mir), float(d[2]))).Shape()


# ------------------------------------------------------------------------------------- shapes
def surface(fn, us, vs):
    A = Array2_gp_Pnt(1, len(us), 1, len(vs))
    for i, u in enumerate(us):
        for j, v in enumerate(vs):
            A.SetValue(i + 1, j + 1, gp_Pnt(*[float(c) for c in fn(u, v)]))
    s = GeomAPI_PointsToBSplineSurface(A, 3, 8, GeomAbs_C2, 1e-3).Surface()
    return BRepBuilderAPI_MakeFace(s, 1e-6).Face()


def beyond(face, d):
    return BRepPrimAPI_MakePrism(face, gp_Vec(*[float(c) for c in d])).Shape()


def edges(shape):
    ex, seen, out = TopExp_Explorer(shape, TopAbs_EDGE), [], []
    while ex.More():
        e = TopoDS.Edge(ex.Current())
        if not any(e.IsSame(s) for s in seen):
            seen.append(e); out.append(e)
        ex.Next()
    return out


def middle(e):
    c = BRepAdaptor_Curve(e); q = c.Value((c.FirstParameter() + c.LastParameter()) / 2)
    return np.array([q.X(), q.Y(), q.Z()])


def biggest(shape):
    ex, best = TopExp_Explorer(shape, TopAbs_SOLID), None
    while ex.More():
        s = ex.Current(); ex.Next()
        if best is None or volume(s) > volume(best): best = s
    return best


def volume(s):
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g); return g.Mass()


def fillet(shape, es, r, name="", tries=(1, .6, .35)):
    """Round some edges; smaller radii when the kernel refuses; the shape as it was when nothing works."""
    es = list(es)
    for k in tries:
        LOG["fillet"] += 1
        try:
            f = BRepFilletAPI_MakeFillet(shape)
            for e in es: f.Add(float(r * k), e)
            f.Build()
            if f.IsDone() and BRepCheck_Analyzer(f.Shape()).IsValid() and volume(f.Shape()) > 0:
                return f.Shape(), r * k
        except Exception as err:                                # noqa: BLE001  (the kernel throws many kinds)
            pass
        LOG["fillet_failed"] += 1
    if len(es) > 1:                                             # one at a time: each edge is found again by its middle
        got = 0
        for p in [middle(e) for e in es]:
            c = [e for e in edges(shape) if np.linalg.norm(middle(e) - p) < .03]
            if c:
                shape, g = fillet(shape, c[:1], r, name + " (one)", (.6,)); got = max(got, g)
        return shape, got
    LOG["why"].append(f"round {name} {r * 1000:.0f} mm")
    return shape, 0


def triangles(shape, gap=.0015, ang=.25, seen_from=None):
    """Points, triangles, exact normals, and which faces lie on the outer skin (``seen_from`` = a test on a face's points)."""
    BRepMesh_IncrementalMesh(shape, gap, False, ang, True)
    V, T, N, n = [], [], [], 0
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face(ex.Current()); ex.Next()
        loc = TopLoc_Location(); t = BRep_Tool.Triangulation_s(f, loc)
        if t is None: continue
        BRepLib_ToolTriangulatedShape.ComputeNormals_s(f, t)
        k = t.NbNodes(); tr = loc.Transformation()
        p = np.array([t.Node(i).Transformed(tr).Coord() for i in range(1, k + 1)])
        q = np.array([t.Normal(i).Transformed(tr).Coord() for i in range(1, k + 1)])
        a = np.array([t.Triangle(i).Get() for i in range(1, t.NbTriangles() + 1)]) - 1
        if f.Orientation() == TopAbs_REVERSED: a, q = a[:, ::-1], -q
        V.append(p), N.append(q), T.append(a + n); n += k
    return np.concatenate(V), np.concatenate(T), np.concatenate(N)


# ------------------------------------------------------------------------------------- a skin with the kit's interface
class CadSkin(kit.Skin):
    """The same calls as the kit's skin, made by the CAD kernel: common, cut, round. ``bodies`` = {inset: solid}."""

    def __init__(self, body, core, lips=True, gap=.0012):
        from mathutils.bvhtree import BVHTree
        t = time.time()
        self.body, self.lips, self.height, self.ratio, self.scores = body, lips, None, 1.0, []
        self.sheet = G.cut(body, core)                          # the body as sheet metal
        V, T, N = triangles(body, gap, .12)
        self.Vm, self.Tm, self.Nm = V, T, N
        self.bvh = BVHTree.FromPolygons(V.tolist(), T.tolist())
        v, tt = kit.weld(V, T, 1e-5)
        import manifold3d as m3
        S = m3.Manifold(m3.Mesh(v.astype(np.float32), tt.astype(np.uint32)))
        self.watertight = S.status() == m3.Error.NoError and S.volume() > 0
        self.solid = S.simplify(.002).as_original(); self.sid = self.solid.original_id()
        self.taken, self.parts, self.tools = [], [], []
        LOG["seconds"] += time.time() - t

    def cut(self, name, cutter, mat, gap=.004, r=.0022, depth=.012, node="body", lift=0.0, keep=True, minus=(), lip=True, take=None, ratio=None):
        LOG["cut"] += 1; t = time.time(); print('   ', name, flush=True)
        try:
            tools = [tool(s) for s in specs(cutter)]
            if not keep:
                self.sheet = G.cut(self.sheet, *tools)
            else:
                piece = G.common(self.sheet, G.fuse(*tools) if len(tools) > 1 else tools[0])
                if not volume(piece) > 1e-7: raise ValueError("nothing left")
                self.sheet = G.cut(self.sheet, *tools)
                self.add(name, piece, mat, node, lift)
            if not BRepCheck_Analyzer(self.sheet).IsValid(): LOG["why"].append(f"{name}: the rest is not valid")
            LOG["seconds"] += time.time() - t
            self.taken.append(cutter(gap / 2))
            return
        except Exception as err:                                # noqa: BLE001
            LOG["cut_fell_back"] += 1; LOG["why"].append(f"cut {name}: {type(err).__name__} {err}"[:90])
            LOG["seconds"] += time.time() - t
        return super().cut(name, cutter, mat, gap, r, depth, node, lift, keep, minus, lip, take, ratio)

    def add(self, name, piece, mat, node, lift):
        """A panel: the edges between the skin and the cut are rounded 2.5 mm (that also makes the seam)."""
        if self.lips and mat not in ("glass", "frit"):
            piece, got = fillet(piece, self.rim(piece), .0025, name)
        V, T, N = triangles(piece)
        if mat in ("glass", "frit"):                            # a pane is its outer face only
            near = np.array([self.bvh.find_nearest(p)[3] < .005 for p in V]); T = T[near[T].all(1)]
        if lift:
            V = V + self.normals(V) * lift
        self.parts.append(kit.Part(name, mat, V, T, N, node))

    def off(self, p):
        return self.bvh.find_nearest(p)[3]

    def rim(self, piece):
        """The edges on the outer skin where a cut wall begins."""
        from OCP.BRepTools import BRepTools
        from OCP.BRepAdaptor import BRepAdaptor_Surface
        out = []
        ex = TopExp_Explorer(piece, TopAbs_FACE)
        while ex.More():
            f = TopoDS.Face(ex.Current()); ex.Next()
            es = edges(f); m = [middle(e) for e in es]
            if max(self.off(p) for p in m) < .003 or min(self.off(p) for p in m) > .0012: continue       # skin, or the inside
            for e, p in zip(es, m):
                c = BRepAdaptor_Curve(e); a, b = c.FirstParameter(), c.LastParameter()
                q = [c.Value(a + (b - a) * k) for k in (.15, .85)]
                if self.off(p) < .0012 and all(self.off((v.X(), v.Y(), v.Z())) < .0012 for v in q) and not any(e.IsSame(o) for o in out): out.append(e)
        return out

    def rest(self, name, mat, minus=(), **kw):
        t = time.time()
        V, T, N = triangles(self.sheet)
        self.parts.append(kit.Part(name, mat, V, T, N, "body"))
        LOG["seconds"] += time.time() - t


def together(shape, es, radii, d=0.0):
    """All edges in one go: ``radii`` = sets of [(test on the edge's middle, radius)], the first set that works."""
    for k, rs in enumerate(radii):
        LOG["fillet"] += 1
        try:
            f = BRepFilletAPI_MakeFillet(shape)
            for e in es:
                p = middle(e)
                f.Add(float(max(next(r for t, r in rs if t(p)) - d, .008)), e)
            f.Build()
            if f.IsDone() and BRepCheck_Analyzer(f.Shape()).IsValid(): return f.Shape(), f"set {k + 1}"
        except Exception as err:                                # noqa: BLE001
            LOG["why"].append(f"set {k + 1}: {type(err).__name__} {str(err)[:50]}")
        LOG["fillet_failed"] += 1
    return shape, "none"


# ------------------------------------------------------------------------------------- the van's body
any_ = lambda p: True
roof_ = lambda p: p[2] > 2.3 and p[0] < -.7
corner_ = lambda p: p[0] > .5 and abs(p[1]) > .6 and p[2] < 1.0
RADII = [[(roof_, .12), (corner_, .10), (any_, .06)], [(roof_, .09), (corner_, .08), (any_, .06)], [(any_, .07)], [(any_, .055)], [(any_, .045)], [(any_, .035)], [(any_, .025)], [(any_, .015)]]


def van_body(van, d=0.0, rounds=True):
    """Side, front, bonnet, screen, roof and back as six kinds of surface; ``d`` = the same body that much smaller."""
    I = np.interp
    zs, xs = np.linspace(.25, 2.75, 7), np.linspace(-5.1, 1.2, 10)
    A = kit.Skin(*van.cage()[:2], solid=2)                      # the same width as way A, read off it at each point
    q = [(x, z, abs(h[0][1])) for x in np.linspace(-4.5, .6, 22) for z in np.linspace(.4, 2.2, 14)
         if z < float(I(x, [-.7, .1, .6], [2.2, 1.55, 1.05])) for h in [A.on((x, 3, z), (0, -1, 0))] if h]
    pol = lambda x, z: np.stack([((x + 2) / 2.6) ** a * ((z - 1.3) / .9) ** b for a in range(4) for b in range(4)], -1)
    q = np.array(q); K = np.linalg.lstsq(pol(q[:, 0], q[:, 1]), q[:, 2], rcond=None)[0]
    side = lambda x, z: (x, float(pol(np.float64(np.clip(x, -4.6, .62)), np.float64(np.clip(z, .4, 2.35))) @ K) - .35 * max(0, x - .62) - .3 * max(0, z - 2.35) - d, z)
    B = G.box(-5.3, -1.3, .30 + d, 6.6, 2.6, 2.6)
    f = surface(side, xs, zs)
    B = G.cut(B, beyond(f, (0, 1, 0)))
    f = surface(lambda x, z: (side(x, z)[0], -side(x, z)[1], z), xs, zs)
    B = G.cut(B, beyond(f, (0, -1, 0)))
    ys = np.linspace(-1.35, 1.35, 13)
    front = lambda y, z: (.782 + .20 * (1 - (y / .84) ** 2) - .45 * max(0, z - .72) ** 1.35 - d, y, z)
    B = G.cut(B, beyond(surface(front, ys, np.linspace(.2, 1.6, 9)), (2, 0, 0)))
    back = lambda y, z: (-4.88 - .04 * (1 - (y / 1.0) ** 2) + .05 * max(0, z - 1.1) ** 1.5 + d, y, z)
    B = G.cut(B, beyond(surface(back, ys, np.linspace(.2, 2.9, 9)), (-2, 0, 0)))
    roof = lambda x, y: (x, y, float(I(x, [-5.2, -4.8, -4.5, -4, -3, -2, -1.6, -1.2, -.9, -.4, .4], [2.34, 2.357, 2.391, 2.408, 2.424, 2.432, 2.419, 2.385, 2.35, 2.30, 2.30])) + .065 * (1 - (y / .9) ** 2) - d)
    B = G.cut(B, beyond(surface(roof, np.linspace(-5.3, .6, 12), ys), (0, 0, 1)))
    screen = lambda y, z: (float(I(z, [.9, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.35, 2.75], [.70, .36, .08, -.206, -.425, -.652, -.90, -1.13, -1.75])) + .15 * (1 - (y / .9) ** 2) - d, y, z)
    bonnet = lambda x, y: (x, y, float(I(x, [-1.6, .0, .216, .466, .666, .833, .95, 1.4], [1.62, 1.41, 1.35, 1.25, 1.15, 1.05, .93, .50])) + .05 * (1 - (y / .9) ** 2) - d)
    B = G.cut(B, G.common(beyond(surface(screen, ys, np.linspace(.6, 2.9, 14)), (3, 0, 0)), beyond(surface(bonnet, np.linspace(-1.6, 1.5, 14), ys), (0, 0, 3))))
    B = biggest(B)
    if rounds:
        cowl = lambda p: .0 < p[0] < .40 and 1.25 < p[2] < 1.55 and abs(p[1]) < .7        # the only hollow edge: stays sharp
        es = [e for e in edges(B) if middle(e)[2] > .325 + d and not cowl(middle(e))]
        sharp = B
        B, got = together(sharp, es, RADII, d)
        print(f"  all {len(es)} edges in one go: {got}")
    return B


def van_parts(near=True, **kw):
    import van
    patch(van)
    keep = van.Skin
    body, core = van_body(van), van_body(van, .016)
    van.Skin = lambda *a, **k: CadSkin(body, core, lips=near)
    try: return van.make(near, **kw)
    finally: van.Skin = keep


CAB = [[(any_, .11)], [(any_, .09)], [(any_, .07)], [(any_, .05)], [(any_, .03)], [(any_, .015)]]


def truck_body(truck, d=0.0):
    """The cab: two sides, a front that leans back in one sweep, a domed roof, a flat back."""
    A = kit.Skin(*truck.cage()[:2], solid=2)

    def fit(pts, k, na, nb, ca, cb):
        pol = lambda a, b: np.stack([((a - ca[0]) / ca[1]) ** i * ((b - cb[0]) / cb[1]) ** j for i in range(na) for j in range(nb)], -1)
        q = np.array(pts); K = np.linalg.lstsq(pol(q[:, 0], q[:, 1]), q[:, 2], rcond=None)[0]
        return lambda a, b: float(pol(np.float64(a), np.float64(b)) @ K)
    hit = lambda o, v, c: (lambda h: None if h is None else h[0][c])(A.on(o, v))
    grab = lambda aa, bb, f: [(a, b, v) for a in aa for b in bb for v in [f(a, b)] if v is not None]
    side = fit(grab(np.linspace(-.7, .85, 14), np.linspace(.4, 2.8, 16), lambda x, z: hit((x, 3, z), (0, -1, 0), 1)), 0, 3, 4, (.1, .9), (1.6, 1.3))
    front = fit(grab(np.linspace(-.95, .95, 13), np.linspace(.4, 2.70, 18), lambda y, z: hit((4, y, z), (-1, 0, 0), 0)), 0, 3, 5, (0, 1.2), (1.6, 1.3))
    roof = fit(grab(np.linspace(-.7, .80, 12), np.linspace(-.85, .85, 11), lambda x, y: hit((x, y, 6), (0, 0, -1), 2)), 0, 4, 3, (.1, .9), (0, 1.2))
    B = G.box(-.88 + d, -1.5, .30 + d, 3, 3, 3.6)
    ys, zs, xs = np.linspace(-1.6, 1.6, 8), np.linspace(.2, 3.75, 10), np.linspace(-1.1, 1.7, 9)
    B = G.cut(B, beyond(surface(lambda x, z: (x, side(x, min(z, 3.3)) - d, z), xs, zs), (0, 1, 0)))
    B = G.cut(B, beyond(surface(lambda x, z: (x, -side(x, min(z, 3.3)) + d, z), xs, zs), (0, -1, 0)))
    B = G.cut(B, beyond(surface(lambda y, z: (front(y, z) - d, y, z), ys, zs), (3, 0, 0)))
    B = G.cut(B, beyond(surface(lambda x, y: (x, y, roof(min(x, 1.1), y) - d), xs, ys), (0, 0, 3)))
    B = biggest(B)
    es = [e for e in edges(B) if middle(e)[2] > .325 + d]
    B, got = together(B, es, CAB, d)
    print(f"  cab: all {len(es)} edges in one go: {got}, {G.solids(B)} solid, {volume(B):.1f} m3", flush=True)
    return B


def parts(name, near=True, **kw):
    import importlib
    if name == "van": return van_parts(near, **kw)
    truck = importlib.import_module("truck")
    patch(truck)
    keep = truck.Skin
    body, core = truck_body(truck), truck_body(truck, .018)
    truck.Skin = lambda *a, **k: CadSkin(body, core, lips=near)
    try: return truck.make(near, **kw)
    finally: truck.Skin = keep
