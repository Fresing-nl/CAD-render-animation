"""Read a STEP file with OpenCascade and write a render cache.

This module never imports bpy. It runs in its own process (Blender's own
Python, started as a subprocess), so a large import never freezes the app
and a crash in OpenCascade cannot take Blender down.

Output (in ``out_dir``):
    tree.json   - assembly tree: one node per assembly / part occurrence
    meshes.npz  - one triangle mesh per *unique* part (repeated bolts are stored once)

Progress is printed to stdout as JSON lines: {"stage": ..., "pct": ..., "msg": ...}

Run directly:
    python step_reader.py model.step out_dir --quality normal
"""

from __future__ import annotations

import argparse
import io
import json
import os
import math
import pickle
import queue
import struct
import subprocess
import sys
import threading
import time

import numpy as np

try:                                   # inside the package (tests, Blender)
    from . import packed
    from . import step_meta, step_preview, step_revision
    from . import tube_mesh
    from ..core import cad_materials
    from ..core import fasteners
    from ..core import hidden_inside
    from ..core import part_hash
    from ..core import simple_fasteners
except ImportError:                    # run as a script by the import job
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "core"))
    import packed                      # noqa: E402  (next to this file)
    import step_preview                # noqa: E402
    import step_revision               # noqa: E402
    import step_meta                   # noqa: E402
    import tube_mesh                   # noqa: E402
    import cad_materials               # noqa: E402
    import fasteners                   # noqa: E402
    import hidden_inside               # noqa: E402
    import part_hash                   # noqa: E402
    import simple_fasteners            # noqa: E402

# Linear deflection relative to each part's size, angular deflection in radians.
QUALITY = {
    "draft": (0.004, 0.50),
    "normal": (0.0015, 0.30),
    "fine": (0.0006, 0.18),
}

# Facets by size (task 0074). The relative deflection above gives every round edge about the same number of
# segments, whatever its size (OpenCascade's angle alone gives about 4 pi / angle: 42 at Normal): an M10 bolt
# got 47 it can never show, a Ø10 m slewing ring 3.7 mm flat spots on its outline. Per Detail:
#   cap_mm      the gap between facet and true surface stays below this: a part whose relative gap could be
#               bigger is meshed in mm instead (its holes keep the Detail's angle, so they keep their segments);
#   small_mm    a standard part (bolt, nut, washer, pin: recognised by its name, core/fasteners.py) whose
#               biggest side is shorter gets
#   small_gap   mm, and small_ang: deflection and angle – about 12 / 20 / 32 segments round (measured: the gap
#               between facet and circle is about half the deflection). Other small parts (end mills, lamps,
#               workpieces) keep the relative deflection: they are often what a close-up shows.
#   tube_gap    mm: a long cable or hose (a round section swept along a curve, task 0325) is meshed by tube_mesh.py –
#               segments round so that the sag stays below this (Ø20 mm: 10 / 16 / 25), rings along only where it
#               bends (the surface between two rings within this of the straight line). A 30 m Stress cable came to
#               ~5,000–9,000 triangles at Normal instead of 31,000–186,000.
FACETS = {
    "draft": {"cap_mm": 2.0, "small_mm": 200.0, "small_gap": 0.7, "small_ang": 1.05, "tube_gap": 0.6},
    "normal": {"cap_mm": 0.5, "small_mm": 200.0, "small_gap": 0.25, "small_ang": 0.63, "tube_gap": 0.2},
    "fine": {"cap_mm": 0.2, "small_mm": 200.0, "small_gap": 0.1, "small_ang": 0.39, "tube_gap": 0.08},
}

CACHE_VERSION = 13         # 3: axes of round faces (joint picking), instance names; 4: CAD material names;
                           # 5: triangle range of every face (f<mesh>), appearance names of face colours;
                           # 6: facets by size (FACETS): capped in mm for big parts, fewer for small ones;
                           # 7: spheres have an axis too (task 0318: domed caps, carbon on a cup);
                           # 8: a mesh key per unique part (task 0324: a model update takes unchanged parts' meshes
                           #    from the old cache, core/part_hash.py)
                           # 9: long cables and hoses meshed by their own rule (task 0325, tube_mesh.py)
                           # 10: a colour set on an assembly occurrence wins over the parts' own inside it (task 0340)
                           # 11: every round face keeps its own radius (``axis_radii``, task 0608)
                           # 12: a body's colour reaches its faces, inside-out patches turned one way, parts without
                           #     faces left out (task 0759)
                           # 13: the body of every meshed face of a part of several bodies (``b<mesh>``) and the
                           #     bodies' names (task 0760: a part split into its bodies, core/bodies.py)
MM_TO_M = 0.001


def emit(stage: str, pct: float, msg: str = "", **extra) -> None:
    data = {"stage": stage, "pct": round(float(pct), 1), "msg": msg}
    data.update(extra)
    sys.stdout.write(json.dumps(data) + "\n")
    sys.stdout.flush()


# --------------------------------------------------------------------------
# OpenCascade helpers
# --------------------------------------------------------------------------

def _occ():
    """Import OpenCascade lazily so the module can be imported without it."""
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TDocStd import TDocStd_Document
    from OCP.TCollection import TCollection_ExtendedString, TCollection_AsciiString
    from OCP.XCAFApp import XCAFApp_Application
    from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool, XCAFDoc_ColorTool, XCAFDoc_ColorType
    from OCP.TDF import TDF_Label, TDF_Tool
    from OCP.TDataStd import TDataStd_Name
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRep import BRep_Tool
    from OCP.BRepLib import BRepLib_ToolTriangulatedShape
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED, TopAbs_SOLID, TopAbs_EDGE
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.TopoDS import TopoDS
    from OCP.TopLoc import TopLoc_Location
    from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.collections import Sequence_TDF_Label
    from OCP.TopoDS import TopoDS_Compound
    from OCP.BRep import BRep_Builder
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_SurfaceType
    from OCP.BinTools import BinTools, BinTools_FormatVersion, BinTools_ShapeSet
    from OCP.TopoDS import TopoDS_Shape, TopoDS_Face
    return locals()


def _label_name(occ, label) -> str:
    attr = occ["TDataStd_Name"]()
    if label.FindAttribute(occ["TDataStd_Name"].GetID_s(), attr):
        try:
            return attr.Get().ToExtString()
        except Exception:  # pragma: no cover - odd encodings
            return ""
    return ""


def _instance_name(occ, inst_label) -> str:
    """Occurrence name ("Frame:1" from Inventor). OpenCascade's own "=>[0:1:1:6]" placeholders are dropped."""
    if inst_label is None:
        return ""
    name = _label_name(occ, inst_label)
    return "" if name.startswith("=>[") else name


def _label_entry(occ, label) -> str:
    s = occ["TCollection_AsciiString"]()
    occ["TDF_Tool"].Entry_s(label, s)
    return s.ToCString()


def _color_of(occ, ctool, label):
    """Colour set on a label (surface colour first, then generic). sRGB 0-1 or None."""
    col = occ["Quantity_Color"]()
    get = getattr(occ["XCAFDoc_ColorTool"], "GetColor_s", None)
    for ctype in (occ["XCAFDoc_ColorType"].XCAFDoc_ColorSurf, occ["XCAFDoc_ColorType"].XCAFDoc_ColorGen):
        try:
            found = get(label, ctype, col) if get else ctool.GetColor(label, ctype, col)
        except Exception:
            found = False
        if found:
            r, g, b = col.Values(occ["Quantity_TOC_sRGB"])
            return (round(r, 4), round(g, 4), round(b, 4))
    return None


def _face_look(colour, face_looks: dict) -> str:
    """Appearance name of a face colour (sRGB), from the styles of single faces in the file."""
    for rgb, name in face_looks.items():
        if all(abs(a - b) <= 0.002 for a, b in zip(colour, rgb)):
            return name
    return ""


def _trsf_to_matrix(trsf) -> list:
    """gp_Trsf -> row-major 4x4 list (translation converted to metres)."""
    m = []
    for r in range(1, 4):
        row = [trsf.Value(r, c) for c in range(1, 4)]
        row.append(trsf.Value(r, 4) * MM_TO_M)
        m.append(row)
    m.append([0.0, 0.0, 0.0, 1.0])
    return m


def _face_colors(occ, stool, ctool, label):
    """Map face (by hash) -> colour for faces coloured individually in the CAD file."""
    result = []
    subs = occ["Sequence_TDF_Label"]()
    try:
        stool.GetSubShapes_s(label, subs)
    except Exception:
        return result
    for i in range(1, subs.Length() + 1):
        sl = subs.Value(i)
        c = _color_of(occ, ctool, sl)
        if c is None:
            continue
        sub_shape = stool.GetShape_s(sl)
        result.append((sub_shape, c))
    return result


MAX_AXES = 400   # per unique part


def _face_axis(occ, face, pts=None):
    """Axis of a round face (cylinder, cone, torus, revolved surface, sphere) as (origin, direction, radius) in mm.

    A sphere (task 0318) has no axis of its own: a domed cap's axis runs from the sphere's centre through the middle
    of the face (``pts``: the face's points, mm, where the caller has them); a face round its centre (a whole ball)
    takes the sphere's own pole axis from the CAD."""
    try:
        surf = occ["BRepAdaptor_Surface"](face, True)
        st = occ["GeomAbs_SurfaceType"]
        t = surf.GetType()
        if t == st.GeomAbs_Cylinder:
            c = surf.Cylinder()
            ax, r = c.Axis(), c.Radius()
        elif t == st.GeomAbs_Cone:
            c = surf.Cone()
            ax, r = c.Axis(), c.RefRadius()
        elif t == st.GeomAbs_Torus:
            c = surf.Torus()
            ax, r = c.Axis(), c.MajorRadius()
        elif t == st.GeomAbs_SurfaceOfRevolution:
            ax, r = surf.AxeOfRevolution(), 0.0
        elif t == st.GeomAbs_Sphere:
            c = surf.Sphere()
            r = c.Radius()
            lo = c.Location()
            centre = np.array((lo.X(), lo.Y(), lo.Z()))
            pd = c.Position().Direction()
            d = np.array((pd.X(), pd.Y(), pd.Z()))
            if pts is not None and len(pts):
                m = np.asarray(pts, np.float64).reshape(-1, 3).mean(0) - centre
                if np.linalg.norm(m) > 0.2 * r:          # a cap: its axis points at its middle …
                    m = m / np.linalg.norm(m)
                    if abs(float(m @ d)) < math.cos(math.radians(15.0)):   # … the CAD's own pole axis when near it
                        d = m                            # (exact for a revolved dome; the points' mean is not)
            return centre, d, float(r)
        else:
            return None
    except Exception:
        return None
    lo, d = ax.Location(), ax.Direction()
    return np.array((lo.X(), lo.Y(), lo.Z())), np.array((d.X(), d.Y(), d.Z())), float(r)


class _Axes:
    """Unique axes of one part; faces on the same line share one axis (its radius = the largest of them).

    Task 0608: ``radii`` = each round face's OWN radius (metres), one per ``faces`` triple – a padeye's Ø76 bore on the
    line of its R120 end reads Ø76, while the line's axis still says 120 for whoever wants the line."""

    def __init__(self):
        self.keys: dict = {}
        self.axes: list[list[float]] = []      # ox, oy, oz, dx, dy, dz, radius (metres)
        self.faces: list[int] = []             # tri_start, tri_count, axis index (flat)
        self.radii: list[float] = []           # the face's own radius (metres), one per face

    def add(self, origin, direction, radius, tri_start: int, tri_count: int) -> None:
        d = direction / (np.linalg.norm(direction) or 1.0)
        nz = np.nonzero(np.abs(d) > 1e-9)[0]
        if len(nz) and d[nz[0]] < 0:
            d = -d                              # one sign per line
        foot = origin - d * float(np.dot(origin, d))   # point on the line closest to the part origin
        key = (tuple(np.round(d, 4)), tuple(np.round(foot, 3)))
        idx = self.keys.get(key)
        if idx is None:
            if len(self.axes) >= MAX_AXES:
                return
            idx = len(self.axes)
            self.keys[key] = idx
            o = foot * MM_TO_M
            self.axes.append([float(o[0]), float(o[1]), float(o[2]), float(d[0]), float(d[1]), float(d[2]),
                              radius * MM_TO_M])
        else:
            self.axes[idx][6] = max(self.axes[idx][6], radius * MM_TO_M)
        self.faces.extend((tri_start, tri_count, idx))
        self.radii.append(float(radius) * MM_TO_M)


def _faces(occ, shape):
    """The faces of a shape in OpenCascade's own order (the same order after a binary copy)."""
    exp = occ["TopExp_Explorer"](shape, occ["TopAbs_FACE"])
    to_face = getattr(occ["TopoDS"], "Face", None) or getattr(occ["TopoDS"], "Face_s")
    while exp.More():
        yield to_face(exp.Current())
        exp.Next()


def _face_colour_list(occ, shape, face_cols):
    """Colour per face (by position in _faces order), None for faces without their own colour.

    Returns None when the part has no individually coloured faces (the usual case)."""
    return _face_colours_of(occ, shape, face_cols)[0]


def _face_colours_of(occ, shape, face_cols):
    """(colour per face or None, the body colour every face has or None) – task 0759.

    ``face_cols``: (sub-shape, colour) from ``_face_colors`` – single faces, and bodies: a solid, a shell, a compound
    of a part of several bodies (one STYLED_ITEM per body; SolidWorks, Creo, Inventor write them so). A body's colour
    goes to its faces, a face's own colour wins over its body's, a smaller body's over the one round it (a shell's over
    its solid's). When every face has the SAME colour and all of it came from bodies, the part is one coloured part:
    (None, that colour) – no face list. Bodies of different colours: (the list, ``BODIES``); faces painted on a part
    whose bodies have no colour: (the list, None) as before; no such colours at all: (None, None)."""
    if not face_cols:
        return None, None
    flist = list(_faces(occ, shape))
    where: dict = {}
    for i, f in enumerate(flist):
        where.setdefault(hash(f), []).append(i)
    out: list = [None] * len(flist)
    rank = [-1] * len(flist)
    face_rank = int(occ["TopAbs_FACE"])
    for sub_shape, c in face_cols:
        try:
            r = int(sub_shape.ShapeType())          # COMPOUND 0 … SOLID 2, SHELL 3, FACE 4: the smaller, the later
        except Exception:
            continue
        targets = (sub_shape,) if r == face_rank else _faces(occ, sub_shape)
        for f in targets:
            for i in where.get(hash(f), ()):
                if r > rank[i] and flist[i].IsSame(f):      # equal rank: the first one stays (as before)
                    out[i], rank[i] = c, r
    if not any(c is not None for c in out):
        return None, None
    if face_rank not in rank and all(c is not None for c in out) and len(set(out)) == 1:
        return None, out[0]
    return out, (BODIES if any(0 <= r < face_rank for r in rank) else None)


BODIES = "bodies"            # task 0759: ``_face_colours_of``'s second answer for a part coloured body by body


def _trsf_arrays(trsf):
    """gp_Trsf -> (3x4 matrix incl. scale, 3x3 rotation, scale factor) for numpy."""
    m = np.array([[trsf.Value(r, c) for c in range(1, 5)] for r in range(1, 4)], dtype=np.float64)
    hv = trsf.HVectorialPart()
    rot = np.array([[hv.Value(r, c) for c in range(1, 4)] for r in range(1, 4)], dtype=np.float64)
    return m, rot, trsf.ScaleFactor()


def _parse_triangulations(data: bytes) -> list:
    """OpenCascade's binary triangulation block -> [(nodes Nx3 f8, triangles Mx3 i4, normals Nx3 f4 or None)].

    Layout (BinTools format 4, x86): "Triangulations <n>\\n", then per triangulation: nodes,
    triangles (int32), has-UV and has-normals (1 byte each), deflection (f8), nodes (3 f8),
    UV (2 f8, if any), triangles (3 i4, 1-based), normals (3 f4, if any)."""
    nl = data.index(b"\n")
    head = data[:nl].split()
    if len(head) != 2 or head[0] != b"Triangulations":
        raise ValueError("not a triangulation block")
    pos = nl + 1
    out = []
    for _ in range(int(head[1])):
        nn, nt = (int(v) for v in np.frombuffer(data, "<i4", 2, pos))
        has_uv, has_n = data[pos + 8], data[pos + 9]
        if nn < 0 or nt < 0 or has_uv > 1 or has_n > 1:
            raise ValueError("unexpected triangulation record")
        pos += 18                                          # counts, flags, deflection
        nodes = np.frombuffer(data, "<f8", nn * 3, pos).reshape(nn, 3)
        pos += nn * 24 + (nn * 16 if has_uv else 0)
        tris = np.frombuffer(data, "<i4", nt * 3, pos).reshape(nt, 3)
        pos += nt * 12
        nrm = None
        if has_n:
            nrm = np.frombuffer(data, "<f4", nn * 3, pos).reshape(nn, 3)
            pos += nn * 12
        out.append((nodes, tris, nrm))
    if pos != len(data):
        raise ValueError("triangulation block has an unexpected length")
    return out


def _bulk_triangulations(occ, entries) -> list | None:
    """Nodes, triangles and normals of all faces in one call (instead of one call per node).

    ``entries``: (face, triangulation) in face order. Returns one record per entry, or None
    when the block does not match the faces (then the caller reads node by node)."""
    try:
        ss = occ["BinTools_ShapeSet"]()
        ss.SetWithTriangles(True)
        ss.SetWithNormals(True)
        builder = occ["BRep_Builder"]()
        index: dict = {}                                   # triangulation -> record (faces of repeated
        for _face, tri in entries:                         # sub-shapes share one triangulation)
            if tri in index:
                continue
            index[tri] = len(index)
            # a bare face holding only this triangulation: the real face's edges would also
            # bring in the neighbours' triangulations and mix up the order
            bare = occ["TopoDS_Face"]()
            builder.MakeFace(bare, tri)
            ss.Add(bare)
        buf = io.BytesIO()
        ss.WriteTriangulation(buf)
        unique = _parse_triangulations(buf.getvalue())
    except Exception:
        return None
    if len(unique) != len(index):
        return None
    records = [unique[index[tri]] for _face, tri in entries]
    for (face, tri), (nodes, tris, _nrm) in zip(entries, records):
        if len(nodes) != tri.NbNodes() or len(tris) != tri.NbTriangles():
            return None
    for k in {0, len(entries) - 1} if entries else ():   # spot check: the block holds the same numbers
        tri = entries[k][1]
        if tuple(records[k][0][0]) != tri.Node(1).Coord() or tuple(records[k][1][-1]) != \
                tri.Triangle(tri.NbTriangles()).Get():
            return None
    return records


def _is_plane(occ, face) -> bool:
    try:
        return occ["BRepAdaptor_Surface"](face, True).GetType() == occ["GeomAbs_SurfaceType"].GeomAbs_Plane
    except Exception:
        return False


def _record_normals(occ, face, tri, rec_normals, n_nodes: int):
    """Normals of one face: from the block, else (the block leaves them out for some faces) from OpenCascade."""
    if rec_normals is not None:                            # normalised in double, as OpenCascade's gp_Dir does
        n = rec_normals.astype(np.float64)
        ln = np.sqrt(n[:, 0] * n[:, 0] + n[:, 1] * n[:, 1] + n[:, 2] * n[:, 2])
        ok = ln > 0
        n[ok] /= ln[ok, None]
        return n
    if not tri.HasNormals():
        return None
    if _is_plane(occ, face):                               # a plane: one normal for every node
        first, last = tri.Normal(1).Coord(), tri.Normal(n_nodes).Coord()
        if first == last:
            return np.tile(np.array(first, dtype=np.float64), (n_nodes, 1))
    normal = tri.Normal
    return np.array([normal(i).Coord() for i in range(1, n_nodes + 1)], dtype=np.float64)


def _part_size(occ, shape) -> float:
    """Biggest side of the part's bounding box in mm (0 when it has none)."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    box = Bnd_Box()
    BRepBndLib.Add_s(shape, box, False)
    if box.IsVoid():
        return 0.0
    lo, hi = box.CornerMin(), box.CornerMax()
    return max(hi.X() - lo.X(), hi.Y() - lo.Y(), hi.Z() - lo.Z())


def is_standard_part(name: str) -> bool:
    """A bolt, nut, washer, pin … by its name: these get fewer segments (task 0074)."""
    try:
        return fasteners.parse(name or "") is not None
    except Exception:
        return False


def mesh_params(lin_rel: float, ang: float, size_mm: float, facets: dict | None, standard: bool = False):
    """(deflection, relative?, angle) for a part of this size (task 0074).

    OpenCascade's relative deflection gives an edge of a part of size S at most lin_rel * S / 2 (its edge
    factor stays between 0.5 and 2). Big parts whose gap could exceed ``cap_mm`` are meshed with the cap in mm;
    small standard parts (``standard``: bolts, nuts … by name) with a fixed small gap and a wider angle.
    Everything else keeps the relative deflection."""
    if not facets or size_mm <= 0:
        return lin_rel, True, ang
    if lin_rel * size_mm / 2.0 > facets["cap_mm"]:
        return facets["cap_mm"], False, ang
    if standard and size_mm < facets["small_mm"]:
        return facets["small_gap"], False, max(ang, facets["small_ang"])
    return lin_rel, True, ang


EDGE_ROUND_MM = 0.01      # task 0759: two faces' edges meet where their points agree to this


def _open_sides(occ, shape):
    """Task 0759: how the faces outside any solid (loose patches, open and closed shells) lie against each other.

    Returns None when every face is in a solid (the usual case: nothing to look at). Else {face number: (group, side)}:
    faces that meet along an edge are one group; a face whose edge runs the SAME way as its neighbour's on that edge
    points the other way (side 1 against its group's side 0). Edges are matched by their points (``EDGE_ROUND_MM``),
    so patches that only touch (each with its own edges – a converted file) count as meeting. An edge used by more than
    two faces, or a group that cannot be put one way (a Moebius strip) is left as it is. Also returns {group: closed}."""
    if not occ["TopExp_Explorer"](shape, occ["TopAbs_FACE"], occ["TopAbs_SOLID"]).More():
        return None
    flist = list(_faces(occ, shape))
    where: dict = {}
    for i, f in enumerate(flist):
        where.setdefault(hash(f), []).append(i)
    open_no = []
    exp = occ["TopExp_Explorer"](shape, occ["TopAbs_FACE"], occ["TopAbs_SOLID"])
    to_face = getattr(occ["TopoDS"], "Face", None) or getattr(occ["TopoDS"], "Face_s")
    to_edge = getattr(occ["TopoDS"], "Edge", None) or getattr(occ["TopoDS"], "Edge_s")
    while exp.More():
        f = to_face(exp.Current())
        exp.Next()
        for i in where.get(hash(f), ()):
            if flist[i].IsSame(f) and flist[i].Orientation() == f.Orientation():
                open_no.append(i)
                break
    BRep_Tool = occ["BRep_Tool"]
    REVERSED = occ["TopAbs_REVERSED"]

    def key_of(p):
        return (round(p.X() / EDGE_ROUND_MM), round(p.Y() / EDGE_ROUND_MM), round(p.Z() / EDGE_ROUND_MM))
    uses: dict = {}                                     # edge key -> [(face number, runs forward)]
    for i in dict.fromkeys(open_no):
        ex = occ["TopExp_Explorer"](flist[i], occ["TopAbs_EDGE"])
        seen = set()
        while ex.More():
            e = to_edge(ex.Current())
            ex.Next()
            try:
                if BRep_Tool.Degenerated_s(e):
                    continue
                c = occ["BRepAdaptor_Curve"](e)
                u0, u1 = c.FirstParameter(), c.LastParameter()
                a, b = key_of(c.Value(u0 + (u1 - u0) / 3.0)), key_of(c.Value(u0 + 2.0 * (u1 - u0) / 3.0))
            except Exception:
                continue
            if a == b:
                continue
            if e.Orientation() == REVERSED:
                a, b = b, a
            k = (a, b) if a < b else (b, a)
            if (k, a < b) in seen:                     # a seam: the face's own edge twice
                continue
            seen.add((k, a < b))
            uses.setdefault(k, []).append((i, a < b))
    links: dict = {}
    open_edge: set = set()
    for k, us in uses.items():
        faces_ = {u[0] for u in us}
        if len(us) == 2 and len(faces_) == 2:
            (f1, d1), (f2, d2) = us
            flip = 1 if d1 == d2 else 0              # the same way along their edge: they point opposite ways
            links.setdefault(f1, []).append((f2, flip))
            links.setdefault(f2, []).append((f1, flip))
        elif len(us) == 1:
            open_edge.add(us[0][0])
    side: dict = {}
    closed: dict = {}
    group = 0
    for start in dict.fromkeys(open_no):
        if start in side:
            continue
        side[start] = (group, 0)
        stack, ok, members = [start], True, [start]
        while stack:
            f = stack.pop()
            for g, flip in links.get(f, ()):
                want = side[f][1] ^ flip
                if g not in side:
                    side[g] = (group, want)
                    members.append(g)
                    stack.append(g)
                elif side[g][1] != want:
                    ok = False
        if not ok:                                      # cannot be put one way: leave it as it is
            for f in members:
                side[f] = (group, 0)
        closed[group] = ok and not any(f in open_edge for f in members)
        group += 1
    return side, closed


def _turn_faces(sides, closed, face_k: dict, pts_mm: list, tris_local: list) -> set:
    """Task 0759: which faces to turn so each group of loose faces points one way – a closed group outwards (its
    volume positive), an open sheet the way most of its area points already (a sheet that is one way stays as it is).
    ``face_k``: face number -> index into ``pts_mm`` / ``tris_local`` (that face's points in mm, its triangles)."""
    area: dict = {}
    vol: dict = {}
    for f, (g, s) in sides.items():
        k = face_k.get(f)
        if k is None:
            continue
        p, t = pts_mm[k], tris_local[k]
        if not len(t):
            continue
        v0, v1, v2 = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
        cr = np.cross(v1 - v0, v2 - v0)
        area[(g, s)] = area.get((g, s), 0.0) + float(np.linalg.norm(cr, axis=1).sum()) * 0.5
        vol[(g, s)] = vol.get((g, s), 0.0) + float(np.einsum("ij,ij->i", v0, cr).sum()) / 6.0
    turn_side: dict = {}
    for g, is_closed in closed.items():
        if is_closed:
            v = vol.get((g, 0), 0.0) - vol.get((g, 1), 0.0)     # side 1 turned
            turn_side[g] = 1 if v >= 0 else 0
        elif area.get((g, 1), 0.0) > 0.0:
            turn_side[g] = 1 if area.get((g, 1), 0.0) <= area.get((g, 0), 0.0) else 0
    return {f for f, (g, s) in sides.items() if turn_side.get(g) == s}


def _mesh_shape(occ, shape, lin_rel, ang, face_colours=None, already_meshed=False, axes: _Axes | None = None,
                bulk: bool = True, face_starts: list | None = None, facets: dict | None = None,
                standard: bool = False, turned: list | None = None, face_nos: list | None = None):
    """Tessellate one part. Returns (positions, normals, triangles, tri_color_idx, colours).

    ``face_colours``: from _face_colour_list (a colour or None per face), or None.
    ``bulk``: read the triangles in one block (False: node by node, the old way).
    ``face_starts``: filled with the first triangle of every meshed face, plus the total at the
    end (the triangles of a face are one block): picking a whole CAD face with a click.
    ``facets``: FACETS[quality] – deflection by the part's size (task 0074); None: relative only.
    ``standard``: a bolt, nut, washer … (``is_standard_part``): fewer segments when small.
    ``turned``: filled with the face numbers turned round (task 0759: loose patches put one way, ``_open_sides``).
    ``face_nos``: filled with the face number (``_faces`` order) of every meshed face, in the order of ``face_starts``
    (task 0760: a face's body)."""
    pre = None                                             # task 0325: a long cable / hose, meshed by its own rule
    if not already_meshed and facets and facets.get("tube_gap"):
        pre = tube_mesh.plan(shape, facets["tube_gap"])
    if not already_meshed and pre is None:
        defl, rel, a = mesh_params(lin_rel, ang, _part_size(occ, shape) if facets else 0.0, facets, standard)
        occ["BRepMesh_IncrementalMesh"](shape, defl, rel, a, True)
    positions, normals, tris, tri_col = [], [], [], []
    palette = []
    offset = 0
    tri_offset = 0
    BRep_Tool = occ["BRep_Tool"]
    TopLoc_Location = occ["TopLoc_Location"]
    compute_normals = occ["BRepLib_ToolTriangulatedShape"].ComputeNormals_s
    REVERSED = occ["TopAbs_REVERSED"]
    faces = []                                             # (face number, face, location, triangulation)
    for face_no, face in enumerate(_faces(occ, shape)):
        if pre is not None:
            if face_no in pre:
                faces.append((face_no, face, face.Location(), None))
            continue
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is None or tri.NbNodes() == 0 or tri.NbTriangles() == 0:
            continue
        if not tri.HasNormals():
            try:
                compute_normals(face, tri)
            except Exception:
                pass
        faces.append((face_no, face, loc, tri))
    records = _bulk_triangulations(occ, [(f, t) for _n, f, _l, t in faces]) if bulk and pre is None else None
    loose = None
    if pre is None:
        try:
            loose = _open_sides(occ, shape)            # task 0759: loose patches – which point which way
        except Exception:
            loose = None
    face_k: dict = {}
    local_t: list = []
    for k, (face_no, face, loc, tri) in enumerate(faces):
        reversed_ = face.Orientation() == REVERSED
        if tri is None:                                    # meshed by tube_mesh (points and normals the surface's own)
            pts, nrm, t = pre[face_no]
            pts = np.asarray(pts, dtype=np.float64)
            nrm = np.array(nrm, dtype=np.float64)
            t = np.asarray(t, dtype=np.int64)
            n_nodes, n_tris = len(pts), len(t)
        elif records is not None:
            n_nodes = tri.NbNodes()
            n_tris = tri.NbTriangles()
            rec_nodes, rec_tris, rec_nrm = records[k]
            pts = rec_nodes.astype(np.float64)
            t = rec_tris.astype(np.int64) - 1
            nrm = _record_normals(occ, face, tri, rec_nrm, n_nodes)
        else:
            n_nodes = tri.NbNodes()
            n_tris = tri.NbTriangles()
            # one call per node / triangle; numpy does the rest
            node = tri.Node
            pts = np.array([node(i).Coord() for i in range(1, n_nodes + 1)], dtype=np.float64)
            nrm = None
            if tri.HasNormals():
                normal = tri.Normal
                nrm = np.array([normal(i).Coord() for i in range(1, n_nodes + 1)], dtype=np.float64)
            triangle = tri.Triangle
            t = np.array([triangle(j).Get() for j in range(1, n_tris + 1)], dtype=np.int64) - 1
        has_n = nrm is not None
        if not has_n:
            nrm = np.zeros((n_nodes, 3), dtype=np.float64)
        if not loc.IsIdentity():
            m, rot, scale = _trsf_arrays(loc.Transformation())
            pts = pts @ m[:, :3].T + m[:, 3]
            if has_n:                          # as gp_Dir.Transform: rotate, normalise, flip on negative scale
                nrm = nrm @ rot.T
                ln = np.linalg.norm(nrm, axis=1, keepdims=True)
                ln[ln == 0] = 1.0
                nrm /= ln
                if scale < 0:
                    nrm = -nrm
        if reversed_ and has_n:
            nrm = -nrm
        if reversed_:
            t = t[:, (0, 2, 1)]
        # face colour
        cidx = -1
        if face_colours:
            colr = face_colours[face_no] if face_no < len(face_colours) else None
            if colr is not None:
                if colr not in palette:
                    palette.append(colr)
                cidx = palette.index(colr)
        if axes is not None:
            fa = _face_axis(occ, face, pts)
            if fa is not None:
                axes.add(fa[0], fa[1], fa[2], tri_offset, n_tris)
        if face_starts is not None:
            face_starts.append(tri_offset)
        if face_nos is not None:
            face_nos.append(face_no)
        if loose is not None:
            face_k[face_no] = len(positions)
            local_t.append(t)
        positions.append(pts)
        normals.append(nrm)
        tris.append(t + offset)
        tri_col.append(np.full(n_tris, cidx, dtype=np.int16))
        offset += n_nodes
        tri_offset += n_tris
    if face_starts is not None:
        face_starts.append(tri_offset)
    if loose is not None and positions:
        for f in _turn_faces(loose[0], loose[1], face_k, positions, local_t):
            k = face_k.get(f)
            if k is not None:                          # turned: its triangles the other way round, its normals too
                tris[k] = tris[k][:, (0, 2, 1)]
                normals[k] = -normals[k]
                if turned is not None:
                    turned.append(f)
    if not positions:
        return None
    pos = np.concatenate(positions) * MM_TO_M
    nrm = np.concatenate(normals)
    # fill missing normals from triangle geometry
    missing = np.linalg.norm(nrm, axis=1) < 0.5
    tri_all = np.concatenate(tris)
    if missing.any():
        v0, v1, v2 = pos[tri_all[:, 0]], pos[tri_all[:, 1]], pos[tri_all[:, 2]]
        fn = np.cross(v1 - v0, v2 - v0)
        acc = np.zeros_like(nrm)
        for k in range(3):
            np.add.at(acc, tri_all[:, k], fn)
        ln = np.linalg.norm(acc, axis=1, keepdims=True)
        ln[ln == 0] = 1
        nrm[missing] = (acc / ln)[missing]
    return (
        pos.astype(np.float32),
        nrm.astype(np.float32),
        tri_all.astype(np.int32),
        np.concatenate(tri_col),
        palette,
    )


# --------------------------------------------------------------------------
# Meshing on all cores
# --------------------------------------------------------------------------
# Reading the file and building the assembly happen in this process. Each unique part is
# then copied (OpenCascade's own binary format, in memory) to helper processes that mesh
# it and turn the triangles into arrays: one part per core at a time, biggest first.

PARALLEL_MIN_BYTES = 3_000_000      # smaller STEP files are done in well under a second anyway
MAX_WORKERS = 24
_JOB, _RESULT, _READY = b"FRJ1", b"FRR1", b"FRW1"
_HEAD = struct.Struct(">4sQ")


HELPER_MEMORY = 400 * 1024 * 1024   # OpenCascade plus one part being meshed, generous


def _free_memory() -> int | None:
    """Free physical memory in bytes, None if unknown."""
    try:
        if os.name == "nt":
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            st = MEMORYSTATUSEX()
            st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MEMORYSTATUSEX)]
            k32.GlobalMemoryStatusEx.restype = ctypes.c_int
            return int(st.ullAvailPhys) if k32.GlobalMemoryStatusEx(ctypes.byref(st)) else None
        return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except Exception:
        return None


def automatic_workers(size: int, free: int | None, cores: int) -> int:
    """Reserve desktop headroom and the STEP document before budgeting mesh helpers."""
    room = 4 if free is None else (free - 2 * 2**30 - 20 * size) // HELPER_MEMORY
    count = min(cores - 1, 12, room)
    return count if count >= 2 else 0


def worker_count(size: int = 0) -> int:
    """Helper processes for meshing (0 = mesh in this process).

    Automatic: leave room for the reader and other applications.
    FRESING_IMPORT_WORKERS overrides the automatic choice."""
    if os.path.basename(sys.executable).lower().startswith("blender"):
        return 0                       # not started as a plain Python: no helpers
    env = os.environ.get("FRESING_IMPORT_WORKERS", "").strip()
    if env.isdigit():
        n = int(env)
    else:
        cores = getattr(os, "process_cpu_count", os.cpu_count)() or 1   # cores this process may use
        return automatic_workers(size, _free_memory(), cores)
    n = min(n, MAX_WORKERS)
    return n if n >= 2 else 0


def _send(stream, tag: bytes, obj) -> None:
    data = pickle.dumps(obj, protocol=pickle.HIGHEST_PROTOCOL)
    stream.write(_HEAD.pack(tag, len(data)))
    stream.write(data)
    stream.flush()


def _recv(stream, tag: bytes):
    head = stream.read(_HEAD.size)
    if len(head) < _HEAD.size:
        raise EOFError("helper stopped")
    got, size = _HEAD.unpack(head)
    if got != tag:
        raise RuntimeError("helper sent something unexpected")
    data = stream.read(size)
    if len(data) < size:
        raise EOFError("helper stopped")
    return pickle.loads(data)


# ---- in a helper process ------------------------------------------------------

def _exit_with_parent(parent_pid: int) -> None:
    """A helper stops at once when the reader stops (also when Cancel kills it)."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        k32.WaitForSingleObject.restype = wintypes.DWORD
        handle = k32.OpenProcess(0x00100000, False, parent_pid)          # SYNCHRONIZE
        if not handle:
            os._exit(0)                                                   # already gone

        def watch():
            k32.WaitForSingleObject(handle, 0xFFFFFFFF)                    # INFINITE
            os._exit(0)
    else:
        def watch():
            while os.getppid() == parent_pid:
                time.sleep(0.5)
            os._exit(0)
    threading.Thread(target=watch, daemon=True).start()


def _mesh_job(occ, mid: int, blob: bytes, face_colours, lin_rel: float, ang: float, facets: dict | None = None,
              standard: bool = False, simple=None):
    """Mesh one part sent as binary BRep. Returns (mid, result, axes, axis_faces, error, face starts, seconds,
    axis radii, face numbers of the meshed faces).
    ``simple``: (kind, d mm) of a fastener the import settings make simple (task 0342), else None."""
    t0 = time.perf_counter()
    if os.environ.get("FRESING_TEST_CRASH_PART") == str(mid):
        os._exit(3)                                  # tests: a helper that dies on one part
    try:
        if os.environ.get("FRESING_TEST_FAIL_PART") == str(mid):
            raise MemoryError("test")                # tests: a part that fails in a helper
        shape = occ["TopoDS_Shape"]()
        occ["BinTools"].Read_s(shape, io.BytesIO(blob))
        axes = _Axes()
        starts: list = []
        nos: list = []
        res = _mesh_shape(occ, shape, lin_rel, ang, face_colours, axes=axes, face_starts=starts, facets=facets,
                          standard=standard, face_nos=nos)
        res, ax, af, starts, ar = simplify(res, axes.axes, axes.faces, starts, simple, axes.radii)
    except Exception as exc:
        return mid, None, [], [], str(exc) or exc.__class__.__name__, [], time.perf_counter() - t0, [], []
    return mid, res, ax, af, None, starts, time.perf_counter() - t0, ar, nos


def simplify(res, axes: list, axis_faces: list, starts: list, simple, radii: list | None = None):
    """Task 0342: a fastener's coarse mesh replaced by its simple shape (``core/simple_fasteners.py``) – one face, its
    main axis kept for joint picking, every triangle in the colour most of its faces had. Anything that cannot be
    read keeps the coarse mesh. Returns (result, axes, axis faces, face starts, axis radii – each round face's own)."""
    radii = list(radii) if radii is not None else []
    if not simple or res is None:
        return res, axes, axis_faces, starts, radii
    kind, d_mm = simple
    try:
        made = simple_fasteners.make(res[0], axes, axis_faces, kind, d_mm)
    except Exception:                                   # never lose a part over its simple shape
        made = None
    if made is None:
        return res, axes, axis_faces, starts, radii
    pos, nrm, tri = made
    tcol, palette = res[3], list(res[4] or [])
    idx = np.asarray(tcol)[np.asarray(tcol) >= 0] if len(tcol) else np.zeros(0, np.int16)
    colour = int(np.bincount(idx).argmax()) if len(idx) else -1
    new_tcol = np.full(len(tri), colour if palette else -1, dtype=np.int16)
    main = simple_fasteners._main_axis(res[0], axes, axis_faces)
    ax = []
    if main is not None:
        o, d = main
        r = float(np.linalg.norm(np.cross(np.asarray(pos, float) - o, d), axis=1).max())
        ax = [[float(o[0]), float(o[1]), float(o[2]), float(d[0]), float(d[1]), float(d[2]), r]]
    return (pos, nrm, tri, new_tcol, palette if colour >= 0 else []), ax, ([0, len(tri), 0] if ax else []), \
        [0, len(tri)], ([ax[0][6]] if ax else [])


def _no_crash_dialog() -> None:
    """Windows: a crash ends the process at once instead of waiting on an error-report window."""
    if os.name == "nt":
        try:
            import ctypes
            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.SetErrorMode.argtypes = [ctypes.c_uint]
            k32.SetErrorMode.restype = ctypes.c_uint
            k32.SetErrorMode(0x0001 | 0x0002)        # SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX
        except Exception:
            pass


def worker_main(parent_pid: int) -> int:
    """Helper loop: jobs come in on stdin, results go out on stdout, until stdin closes."""
    _no_crash_dialog()
    _exit_with_parent(parent_pid)
    if os.name != "nt":
        try:
            os.nice(5)               # Windows: the reader starts helpers below normal priority
        except OSError:
            pass
    out_fd = os.dup(1)
    devnull = os.open(os.devnull, os.O_WRONLY)
    os.dup2(devnull, 1)              # anything OpenCascade prints must not end up in the result stream
    sys.stdout = open(os.devnull, "w")
    if os.name == "nt":
        import msvcrt
        msvcrt.setmode(0, os.O_BINARY)
        msvcrt.setmode(out_fd, os.O_BINARY)
    out = os.fdopen(out_fd, "wb")
    inp = sys.stdin.buffer
    occ = _occ()
    _send(out, _READY, os.getpid())
    while True:
        try:
            job = _recv(inp, _JOB)
        except EOFError:
            return 0
        _send(out, _RESULT, _mesh_job(occ, *job))


# ---- in the reader ----------------------------------------------------------------

def _kill_on_close_job():
    """Windows job object that ends its processes when the reader ends (also when it is killed)."""
    import ctypes
    from ctypes import wintypes

    class IO_COUNTERS(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ulonglong) for n in (
            "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
            "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

    class BASIC_LIMITS(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                    ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                    ("SchedulingClass", wintypes.DWORD)]

    class EXTENDED_LIMITS(ctypes.Structure):
        _fields_ = [("BasicLimitInformation", BASIC_LIMITS), ("IoInfo", IO_COUNTERS),
                    ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcessMemoryLimit", ctypes.c_size_t), ("PeakJobMemoryLimit", ctypes.c_size_t)]

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    k32.CreateJobObjectW.restype = wintypes.HANDLE
    k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k32.SetInformationJobObject.restype = wintypes.BOOL
    k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    k32.AssignProcessToJobObject.restype = wintypes.BOOL
    job = k32.CreateJobObjectW(None, None)
    if not job:
        return None, None
    info = EXTENDED_LIMITS()
    info.BasicLimitInformation.LimitFlags = 0x00002000            # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):   # ExtendedLimitInformation
        return None, None

    def assign(proc) -> None:
        if not k32.AssignProcessToJobObject(job, int(proc._handle)):
            sys.stderr.write(f"helper not in job (error {ctypes.get_last_error()}); it stops by itself\n")
    return job, assign


def _die_with_parent() -> None:            # Linux: runs in the helper just before it starts
    import ctypes
    import signal
    ctypes.CDLL(None, use_errno=True).prctl(1, int(signal.SIGKILL))   # PR_SET_PDEATHSIG


class _Helpers:
    """Mesh helpers, started only once we know the number of jobs left after reuse."""

    def __init__(self, n: int):
        self.procs: list[subprocess.Popen] = []
        self.started = 0
        self._job = None                     # kept open as long as the reader runs
        kwargs: dict = {}
        assign = None
        if os.name == "nt":
            kwargs["creationflags"] = 0x08000000 | 0x00004000   # CREATE_NO_WINDOW | BELOW_NORMAL_PRIORITY_CLASS
            try:
                self._job, assign = _kill_on_close_job()
            except Exception:
                assign = None                # the helpers still stop by themselves, a bit later
        elif sys.platform.startswith("linux"):
            kwargs["preexec_fn"] = _die_with_parent
        cmd = [sys.executable, os.path.abspath(__file__), "--worker", str(os.getpid())]
        for _ in range(n):
            try:
                proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, **kwargs)
            except OSError:
                break
            if assign is not None:
                try:
                    assign(proc)
                except Exception:
                    pass
            self.procs.append(proc)

    def run(self, jobs: list, on_result) -> tuple:
        """Hand out ``jobs`` (biggest first); ``on_result`` is called here for every result.

        Returns (mid, reason) for parts a helper stopped on, and the jobs nobody took.
        ``self.started``: helpers that came up."""
        todo: "queue.Queue" = queue.Queue()
        for job in jobs:
            todo.put(job)
        results: "queue.Queue" = queue.Queue()
        threads = [threading.Thread(target=self._feed, args=(p, todo, results), daemon=True) for p in self.procs]
        for t in threads:
            t.start()
        lost = []
        self.started = 0
        while any(t.is_alive() for t in threads) or not results.empty():
            try:
                kind, payload = results.get(timeout=0.2)
            except queue.Empty:
                continue
            if kind == "ok":
                on_result(payload)
            elif kind == "ready":
                self.started += 1
            else:
                lost.append(payload)
        left = []
        while True:
            try:
                left.append(todo.get_nowait())
            except queue.Empty:
                break
        return lost, left

    @staticmethod
    def _feed(proc, todo, results) -> None:
        try:
            _recv(proc.stdout, _READY)
        except Exception:
            return                                   # helper did not start: it takes no work
        results.put(("ready", None))
        while True:
            try:
                job = todo.get_nowait()
            except queue.Empty:
                return
            try:
                _send(proc.stdin, _JOB, job)
            except Exception:
                todo.put(job)                         # this helper is gone: the part goes to another one
                return
            mid = job[0]
            del job[1:]                               # free the part copy while it is being meshed
            try:
                reply = _recv(proc.stdout, _RESULT)
            except Exception as exc:
                results.put(("lost", (mid, str(exc) or "helper stopped")))
                return
            results.put(("ok", reply))

    def close(self) -> None:
        for p in self.procs:
            try:
                p.stdin.close()
            except Exception:
                pass
        end = time.time() + 3.0
        for p in self.procs:
            try:
                p.wait(timeout=max(0.1, end - time.time()))
            except Exception:
                p.kill()
            for s in (p.stdout,):
                try:
                    s.close()
                except Exception:
                    pass


def _part_blob(occ, shape) -> bytes:
    buf = io.BytesIO()
    occ["BinTools"].Write_s(shape, buf, False, False, occ["BinTools_FormatVersion"].BinTools_FormatVersion_CURRENT)
    return buf.getvalue()


# --------------------------------------------------------------------------
# Main reader
# --------------------------------------------------------------------------

def _old_cache(reuse_dir: str | None):
    """The cache of the revision a model update replaces (task 0324): ({mesh key: old mesh id}, old mesh metas, its
    meshes.npz opened lazily), or None when there is none to use (another cache version, no keys, unreadable)."""
    if not reuse_dir:
        return None
    try:
        with open(os.path.join(reuse_dir, "tree.json"), encoding="utf-8") as fh:
            head = json.load(fh)
        if head.get("version") != CACHE_VERSION:
            return None
        metas = head.get("meshes") or []
        by_key: dict = {}
        for mid, meta in enumerate(metas):
            key = meta.get("key") if isinstance(meta, dict) else None
            if isinstance(key, str) and key and key not in by_key and int(meta.get("tris") or 0) > 0:
                by_key[key] = mid
        if not by_key:
            return None
        arrays = np.load(os.path.join(reuse_dir, "meshes.npz"))
    except Exception:                           # any doubt: every part is meshed again
        return None
    return by_key, metas, arrays


def _take_old(old, key: str):
    """The old cache's mesh of ``key`` in the shape a mesher's reply has: ((positions, normals, triangles, colour
    per triangle, palette), axes, axis faces, face starts, axis radii) – None when anything does not add up."""
    by_key, metas, arrays = old
    omid = by_key.get(key)
    if omid is None:
        return None
    try:
        meta = metas[omid]
        pos = np.array(arrays[f"p{omid}"], dtype=np.float32)
        nrm = np.array(arrays[f"n{omid}"], dtype=np.float32)
        tri = np.array(arrays[f"t{omid}"], dtype=np.int32)
        if pos.ndim != 2 or pos.shape[1] != 3 or nrm.shape != pos.shape or tri.ndim != 2 or tri.shape[1] != 3 \
                or len(tri) != int(meta.get("tris") or -1) or (len(tri) and int(tri.max()) >= len(pos)):
            return None
        palette = [tuple(c) for c in meta.get("palette") or []]
        if palette:
            tcol = np.array(arrays[f"c{omid}"], dtype=np.int16)
            if len(tcol) != len(tri):
                return None
        else:
            tcol = np.full(len(tri), -1, dtype=np.int16)
        starts = [int(v) for v in arrays[f"f{omid}"]] if f"f{omid}" in arrays.files else []
        af = list(meta.get("axis_faces") or [])
        ar = [float(v) for v in meta.get("axis_radii") or []]
        if len(ar) != len(af) // 3:
            return None
        bodies = None                                # task 0760: the body of each meshed face
        if f"b{omid}" in arrays.files:
            bodies = [int(v) for v in arrays[f"b{omid}"]]
            if len(bodies) != len(starts) - 1:
                return None
        return (pos, nrm, tri, tcol, palette), list(meta.get("axes") or []), af, starts, ar, bodies
    except Exception:
        return None


# ---- task 0342: what the import settings leave out ---------------------------------------------------------------

LEAVE_FASTENERS = ("simple", "leave")          # "include" (the default) is never stored


def leave_options(leave) -> dict:
    """The leave-out options in one form: {"min_mm": > 0, "fasteners": "simple" | "leave", "skip": [uid, …] sorted};
    the defaults are left out, so every part as it is = {}."""
    out: dict = {}
    if not isinstance(leave, dict):
        return out
    try:
        mm = float(leave.get("min_mm") or 0.0)
    except (TypeError, ValueError):
        mm = 0.0
    if math.isfinite(mm) and mm > 0:
        out["min_mm"] = round(mm, 3)
    if leave.get("fasteners") in LEAVE_FASTENERS:
        out["fasteners"] = leave["fasteners"]
    raw = leave.get("skip") or ()
    if isinstance(raw, str):                  # one uid, not a bag of letters (independent test of 0342)
        raw = (raw,)
    skip = sorted({str(u) for u in raw if u})
    if skip:
        out["skip"] = skip
    if leave.get("hidden") is True:             # task 0341: parts hidden inside others, after meshing
        out["hidden"] = True
    return out


def _simple_info(name: str):
    """(kind, d in mm) of a fastener's name for its simple shape (task 0342); None when it is no fastener."""
    try:
        info = fasteners.parse(name or "")
    except Exception:
        return None
    if info is None:
        return None
    return info.kind, simple_fasteners.size_of(info.size)


def _most_area(arrays: dict, mid: int, n: int) -> int:
    """The palette entry (0 … n - 1) that covers the most surface of mesh ``mid`` (task 0759)."""
    p, t, c = arrays[f"p{mid}"], arrays[f"t{mid}"], arrays[f"c{mid}"]
    a = np.linalg.norm(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]), axis=1)
    keep = c >= 0
    return int(np.bincount(c[keep], weights=a[keep], minlength=n).argmax())


def _bodies_of(occ, shape):
    """Task 0760: (body number per face in ``_faces`` order, solids) of a part of several bodies – each solid a body,
    the faces outside every solid (loose surfaces) together one more body numbered ``solids`` – or None for a part of
    one body (one solid alone, or no solid at all: a surface model stays one part)."""
    try:
        exp = occ["TopExp_Explorer"](shape, occ["TopAbs_SOLID"])
        solids = []
        while exp.More():
            solids.append(exp.Current())
            exp.Next()
        if not solids:
            return None
        loose = occ["TopExp_Explorer"](shape, occ["TopAbs_FACE"], occ["TopAbs_SOLID"]).More()
        if len(solids) < 2 and not loose:
            return None
        flist = list(_faces(occ, shape))
        where: dict = {}
        for i, f in enumerate(flist):
            where.setdefault(hash(f), []).append(i)
        body = [len(solids)] * len(flist)            # loose until a solid claims it
        for k, solid in enumerate(solids):
            for f in _faces(occ, solid):
                for i in where.get(hash(f), ()):
                    if body[i] == len(solids) and flist[i].IsSame(f):
                        body[i] = k
        return body, solids
    except Exception:                                # never let the count stop an import
        return None


def _body_names(occ, reader, shape, info) -> list:
    """Task 0760: the name of each body in the file ('' where it has none – most writers leave a solid unnamed;
    SolidWorks names it after its feature), then '' for the loose surfaces when there are any. Read from the reader's
    own record of which STEP entity made which solid (only parts of several bodies, a few calls each)."""
    body, solids = info
    names = []
    try:
        tr = reader.Reader().WS().TransferReader()
    except Exception:
        tr = None
    for solid in solids:
        name = ""
        if tr is not None:
            for mode in (1, -1):
                try:
                    ent = tr.EntityFromShapeResult(solid, mode)
                    if ent is not None and hasattr(ent, "Name"):
                        name = (ent.Name().ToCString() or "").strip()
                        break
                except Exception:
                    continue
        names.append(name if name and name.lower() not in ("none", "nonamed") else "")
    if any(b == len(solids) for b in body):
        names.append("")
    return names


def _faceless(occ, mesh_labels: list) -> set:
    """Task 0759: the unique parts whose shape has no face at all (only lines or points – a supplier's sketch, a
    centre line): nothing to mesh or show."""
    out = set()
    for mid, label in enumerate(mesh_labels):
        try:
            shape = occ["XCAFDoc_ShapeTool"].GetShape_s(label)
            if shape.IsNull() or not occ["TopExp_Explorer"](shape, occ["TopAbs_FACE"]).More():
                out.add(mid)
        except Exception:
            continue
    return out


def _leave_out(occ, nodes: list, mesh_labels: list, mesh_names: list, leave: dict, faceless: set = frozenset()):
    """Drop what the import settings leave out, before meshing (task 0342). Reasons in order: an unticked
    sub-assembly, a fastener (Leave out), a part smaller than ``min_mm`` (its own box's largest side); task 0759: a
    part with no faces (``faceless``: mesh numbers), whatever the settings. An assembly with no part left is not made
    (one that had none in the file stays); uids stay the file's own.

    Returns (nodes, mesh labels, mesh names, left out [{uid, name, reason, size_mm}], unticked uids not in the file).
    Raises when nothing would be left."""
    skip = set(leave.get("skip") or ())
    min_mm = float(leave.get("min_mm") or 0.0)
    drop_fasteners = leave.get("fasteners") == "leave"
    found = {n["uid"] for n in nodes} & skip
    reason: list = [None] * len(nodes)
    sizes: dict = {}
    standard: dict = {}
    for i, n in enumerate(nodes):                     # parents come before their children
        p = n["parent"]
        if n["uid"] in skip or (p >= 0 and reason[p] == "subassembly"):
            reason[i] = "subassembly"
            continue
        if n["kind"] != "part":
            continue
        if n["mesh"] in faceless:
            reason[i] = "no_faces"
            continue
        if drop_fasteners:
            name = n["name"]
            if name not in standard:
                standard[name] = is_standard_part(name)
            if standard[name]:
                reason[i] = "fasteners"
                continue
        if min_mm > 0:
            mid = n["mesh"]
            if mid not in sizes:
                try:
                    sizes[mid] = _part_size(occ, occ["XCAFDoc_ShapeTool"].GetShape_s(mesh_labels[mid]))
                except Exception:
                    sizes[mid] = math.inf                 # (no box: kept)
            if sizes[mid] < min_mm:
                reason[i] = "size"
    has_part = [False] * len(nodes)
    keeps = [False] * len(nodes)
    for i in range(len(nodes) - 1, -1, -1):           # children after their parents: walk back up
        n = nodes[i]
        if n["kind"] == "part":
            has_part[i] = True
            keeps[i] = reason[i] is None
        p = n["parent"]
        if p >= 0:
            has_part[p] = has_part[p] or has_part[i]
            keeps[p] = keeps[p] or keeps[i]
    keep = [reason[i] is None and (keeps[i] or not has_part[i]) for i in range(len(nodes))]
    if not any(keeps[i] for i in range(len(nodes)) if nodes[i]["kind"] == "part") and \
            any(n["kind"] == "part" for n in nodes):
        if all(reason[i] == "no_faces" for i in range(len(nodes)) if nodes[i]["kind"] == "part"):
            raise RuntimeError("Nothing to show: every part in this file has only lines or points, no faces")
        raise RuntimeError("Every part was left out by the import settings: import it with fewer parts left out")
    new_index: dict = {}
    mesh_map: dict = {}
    out_nodes: list = []
    left: list = []
    for i, n in enumerate(nodes):
        if not keep[i]:
            if n["kind"] == "part":
                row = {"uid": n["uid"], "name": n["name"], "reason": reason[i] or "subassembly"}
                if reason[i] == "size":
                    row["size_mm"] = round(float(sizes.get(n["mesh"], 0.0)), 2)
                left.append(row)
            continue
        m = dict(n)
        m["parent"] = new_index.get(n["parent"], -1) if n["parent"] >= 0 else -1
        if n["kind"] == "part":
            mid = n["mesh"]
            if mid not in mesh_map:
                mesh_map[mid] = len(mesh_map)
            m["mesh"] = mesh_map[mid]
        new_index[i] = len(out_nodes)
        out_nodes.append(m)
    order = sorted(mesh_map, key=mesh_map.get)
    return (out_nodes, [mesh_labels[k] for k in order], [mesh_names[k] for k in order], left,
            sorted(skip - found))


def _world_matrices(nodes: list) -> list:
    """Every node's matrix in the model's coordinates (parents come before their children)."""
    out: list = []
    for n in nodes:
        m = np.array(n.get("matrix") or np.eye(4), dtype=np.float64).reshape(4, 4)
        out.append(m if n["parent"] < 0 else out[n["parent"]] @ m)
    return out


def _hidden_candidates(nodes: list, arrays: dict) -> tuple:
    """Task 0341: the placed parts no outside air reaches in a grid of the model (``core/hidden_inside.py``) – only
    candidates: the app confirms each with rays before it leaves one out (``blender/hidden_check.py``), since the grid
    closes gaps narrower than its cells. Returns (their uids, the test's numbers)."""
    world = _world_matrices(nodes)
    meshes: dict = {}
    placed: list = []
    which: list = []
    for i, n in enumerate(nodes):
        mid = n.get("mesh", -1) if n["kind"] == "part" else -1
        if mid is None or mid < 0:
            continue
        if mid not in meshes and f"p{mid}" in arrays:
            meshes[mid] = (arrays[f"p{mid}"], arrays[f"t{mid}"])
        placed.append((mid, world[i]))
        which.append(i)
    res = hidden_inside.hidden_parts(meshes, placed)
    numbers = {"cell_mm": round(res.cell * 1000.0, 1), "seconds": round(res.seconds, 2), "samples": res.samples}
    uids = [nodes[which[k]]["uid"] for k in res.hidden]
    if len(uids) >= len(which):                          # (never) everything: nothing is a candidate
        uids = []
    return uids, numbers


def _preview(make_boxes, pct):
    try:
        boxes = make_boxes()
        if boxes is not None and len(boxes) and np.isfinite(boxes).all():
            emit("preview", pct, "Rough view of the largest parts", boxes=boxes.tolist())
    except Exception:  # an unexpected STEP layout must not stop the reader
        pass


def read_step(path: str, out_dir: str, quality: str = "normal", workers: int | None = None,
              reuse_dir: str | None = None, leave: dict | None = None, preview: bool = False) -> dict:
    """``workers``: helper processes for meshing; None = automatic (CPU and memory budget, big files only).
    ``reuse_dir``: the cache of the revision a model update replaces – parts whose mesh key is in it take its mesh
    instead of being meshed again (task 0324). ``leave``: what the import settings leave out or make simple (task
    0342, ``leave_options``); None / {} = every part as it is."""
    path, out_dir = os.fspath(path), os.fspath(out_dir)
    before = os.stat(packed.on_disk(path))
    if workers is None:
        workers = worker_count(before.st_size)
        if before.st_size < PARALLEL_MIN_BYTES and not os.environ.get("FRESING_IMPORT_WORKERS"):
            workers = 0
    os.makedirs(out_dir, exist_ok=True)
    index, hits, source = {}, {}, path
    t0 = time.time()
    if preview and not leave_options(leave):
        _preview(lambda: step_preview.early(path, step_revision._REP), 1)
    if not leave_options(leave):
        index, hits, source = step_revision.prepare(path, out_dir, reuse_dir, quality, CACHE_VERSION)
    elapsed = time.time() - t0
    try:
        info = _read_step(path, out_dir, quality, workers, reuse_dir, leave, source, hits, elapsed, preview)
    except Exception:
        if not hits:
            raise
        # A missing array, an unexpected transfer or a damaged index must
        # never turn a stand-in into a part of the project.
        emit("read", 2, "Reading the full revision")
        info = _read_step(path, out_dir, quality, workers, reuse_dir, leave)
    finally:
        if source != path:
            os.remove(source)
    if before.st_size != info["source_size"] or before.st_mtime_ns != info["source_mtime_ns"]:
        raise RuntimeError("The STEP file changed while it was being read. Import it again.")
    step_revision.save(out_dir, index, info["meshes"])
    return info


def _read_step(path: str, out_dir: str, quality: str, workers: int, reuse_dir: str | None = None,
               leave: dict | None = None, source=None, hits=None, index_time=0.0, preview=False) -> dict:
    hits = hits or {}
    t0 = time.time()
    occ = _occ()
    t_startup = time.time() - t0
    lin_rel, ang = QUALITY.get(quality, QUALITY["normal"])
    facets = FACETS.get(quality, FACETS["normal"])
    os.makedirs(out_dir, exist_ok=True)

    emit("read", 2, "Reading STEP file")
    app = occ["XCAFApp_Application"].GetApplication_s()
    doc = occ["TDocStd_Document"](occ["TCollection_ExtendedString"]("XmlXCAF"))
    app.InitDocument(doc)
    reader = occ["STEPCAFControl_Reader"]()
    reader.SetColorMode(True)
    reader.SetNameMode(True)
    reader.SetLayerMode(False)
    reader.SetPropsMode(False)
    plain = packed.plain(source or path, out_dir)        # task 0848: the app's own crane files are shipped packed
    status = reader.ReadFile(plain)
    if plain != (source or path):
        os.remove(plain)
    if status != occ["IFSelect_RetDone"]:
        raise RuntimeError(f"Could not read STEP file (status {status})")
    t_parse = time.time() - t0                 # task 0366: the stages for the PC check's "where the import time goes"
    emit("transfer", 25, "Building assembly structure")
    if not reader.Transfer(doc):
        raise RuntimeError("STEP transfer failed")
    t_read = time.time() - t0

    # material and appearance names per product, straight from the file text (empty for AP203)
    tm = time.time()
    face_looks: dict = {}                    # colour of a single painted face -> its appearance name
    try:
        cad_meta = step_meta.read(path, faces=face_looks)
    except Exception as exc:  # never let names stop an import
        cad_meta = {}
        face_looks = {}
        emit("warning", 26, f"Could not read material names: {exc}")
    t_meta = time.time() - tm

    stool = occ["XCAFDoc_DocumentTool"].ShapeTool_s(doc.Main())
    ctool = occ["XCAFDoc_DocumentTool"].ColorTool_s(doc.Main())

    nodes: list[dict] = []
    mesh_index: dict[str, int] = {}      # label entry -> mesh id
    mesh_labels: list = []               # mesh id -> referred label
    mesh_names: list[str] = []
    stored_keys = {}

    def add_node(label, parent: int, trsf, inst_label, sibling_counts: dict):
        own_name = _label_name(occ, label)
        stored = hits.get(own_name)
        if stored:
            own_name = stored[0]
        name = own_name or (_label_name(occ, inst_label) if inst_label is not None else "") or "Unnamed"
        count = sibling_counts.get(name, 0) + 1
        sibling_counts[name] = count
        parent_uid = nodes[parent]["uid"] if parent >= 0 else ""
        uid = f"{parent_uid}/{name}#{count}" if parent_uid else f"{name}#{count}"
        node = {
            "uid": uid,
            "name": name,
            "instance": _instance_name(occ, inst_label),
            "parent": parent,
            "matrix": _trsf_to_matrix(trsf) if trsf is not None else None,
            "kind": "assembly",
            "mesh": -1,
            "color": None,
        }
        meta = cad_meta.get(own_name.strip()) if cad_meta and own_name else None
        if meta:
            # "material": the name that decides the look (a known appearance, else the material);
            # the raw names are kept as well
            look = cad_materials.pick(meta["appearance"], meta["material"])
            if look:
                node["material"] = look
            if meta["material"]:
                node["material_name"] = meta["material"]
            if meta["appearance"]:
                node["appearance"] = meta["appearance"]
        idx = len(nodes)
        nodes.append(node)
        # a colour set on an occurrence in an assembly (Inventor: a component's appearance; STEP: an over-riding
        # style) wins over the part's own – also for everything inside a sub-assembly painted that way, the outermost
        # one first (task 0340: a welding part painted in its welding assembly; Inventor writes the material's colour
        # on every solid, so the paint would never reach a part)
        inst_col = _color_of(occ, ctool, inst_label) if inst_label is not None else None
        occ_col = (nodes[parent].get("occ_color") if parent >= 0 else None) or inst_col
        node["occ_color"] = occ_col
        col = occ_col if occ_col is not None else _color_of(occ, ctool, label)
        node["color"] = col
        # colour set on an assembly occurrence applies to everything inside it
        node["inherited_color"] = col or (nodes[parent].get("inherited_color") if parent >= 0 else None)

        if occ["XCAFDoc_ShapeTool"].IsAssembly_s(label):
            comps = occ["Sequence_TDF_Label"]()
            occ["XCAFDoc_ShapeTool"].GetComponents_s(label, comps, False)
            counts: dict = {}
            for i in range(1, comps.Length() + 1):
                comp = comps.Value(i)
                ref = occ["TDF_Label"]()
                if not occ["XCAFDoc_ShapeTool"].GetReferredShape_s(comp, ref):
                    continue
                loc = occ["XCAFDoc_ShapeTool"].GetLocation_s(comp)
                add_node(ref, idx, loc.Transformation(), comp, counts)
        else:
            node["kind"] = "part"
            entry = _label_entry(occ, label)
            if entry not in mesh_index:
                mesh_index[entry] = len(mesh_labels)
                mesh_labels.append(label)
                mesh_names.append(name)
                if stored:
                    stored_keys[mesh_index[entry]] = stored[1]
            node["mesh"] = mesh_index[entry]
        return idx

    t_tree = time.time()
    free = occ["Sequence_TDF_Label"]()
    stool.GetFreeShapes(free)
    root_counts: dict = {}
    for i in range(1, free.Length() + 1):
        lab = free.Value(i)
        loc = occ["XCAFDoc_ShapeTool"].GetLocation_s(lab)
        add_node(lab, -1, loc.Transformation(), None, root_counts)

    t_tree = time.time() - t_tree
    leave = leave_options(leave)
    left_out: list = []
    skip_not_found: list = []
    t_leave = time.time()
    faceless = _faceless(occ, mesh_labels)     # task 0759: a part of only lines or points has nothing to show
    if leave or faceless:                      # task 0342: dropped before anything is meshed
        nodes, mesh_labels, mesh_names, left_out, skip_not_found = _leave_out(occ, nodes, mesh_labels, mesh_names,
                                                                             leave, faceless)
        by_settings = sum(1 for r in left_out if r["reason"] != "no_faces")
        if by_settings:
            emit("structure", 29, f"{by_settings} part{'s' if by_settings != 1 else ''} left out by the import "
                                  "settings")
        if len(left_out) > by_settings:
            n = len(left_out) - by_settings
            emit("warning", 29, f"{n} part{'s' if n != 1 else ''} with only lines or points (no faces) left out")
    t_leave = time.time() - t_leave
    n_parts = sum(1 for n in nodes if n["kind"] == "part")
    n_unique = len(mesh_labels)
    emit("structure", 30, f"{n_unique} unique part{'s' if n_unique != 1 else ''}, "
                          f"{n_parts} placed part{'s' if n_parts != 1 else ''}")

    # ---- tessellate unique parts -------------------------------------------
    arrays: dict[str, np.ndarray] = {}
    mesh_meta: list[dict] = []
    total = max(1, len(mesh_labels))
    tri_total = 0
    t1 = time.time()
    # Each part is tessellated on its own: the deflection is relative to the part's size,
    # so small parts (bolts) stay smooth next to big frames. With helper processes every
    # core meshes its own part; OpenCascade also uses all cores within a big part.
    shapes = [occ["XCAFDoc_ShapeTool"].GetShape_s(label) for label in mesh_labels]
    if preview and not hits:
        _preview(lambda: step_preview.transferred(shapes, nodes, _world_matrices(nodes)), 30)
    face_colours, body_colour = [], []             # task 0759: bodies' colours reach their faces
    for mid, label in enumerate(mesh_labels):
        fc, bc = _face_colours_of(occ, shapes[mid], _face_colors(occ, stool, ctool, label))
        face_colours.append(fc)
        body_colour.append(bc)
    standard = [is_standard_part(mesh_names[mid]) for mid in range(len(mesh_labels))]
    tb = time.time()
    body_info = [_bodies_of(occ, shape) for shape in shapes]      # task 0760: parts of several bodies
    face_body: list = [None] * len(mesh_labels)                    # the body of each meshed face (when several)
    t_bodies = time.time() - tb
    simple = [_simple_info(mesh_names[mid]) if leave.get("fasteners") == "simple" and standard[mid] else None
              for mid in range(len(mesh_labels))]     # task 0342: fasteners made simple (meshed coarse first)
    simple_lin, simple_ang = QUALITY["draft"]
    simple_facets = dict(FACETS["draft"], simple=1.0)

    def params(mid: int) -> tuple:
        """(lin_rel, ang, facets) a part is meshed with."""
        return (simple_lin, simple_ang, simple_facets) if simple[mid] else (lin_rel, ang, facets)
    results: list = [None] * len(mesh_labels)       # (mesh result, axes, axis faces, error, face starts)
    counter = [0]
    where = [""]
    use_helpers = workers >= 2 and len(mesh_labels) >= 2

    # mesh keys (task 0324): the part's binary copy (what the helpers get anyway) + how it is meshed
    th = time.time()
    blobs: list = [None] * len(shapes)
    keys = [""] * len(shapes)
    skipped = set(stored_keys)
    if hits and (faceless or len(skipped) != len(hits)):
        raise step_revision.Mismatch
    for mid in range(len(shapes)):
        if mid in skipped:
            keys[mid] = stored_keys[mid]
            if face_colours[mid] or body_info[mid]:
                raise step_revision.Mismatch
            continue
        try:
            blob = _part_blob(occ, shapes[mid])
        except Exception:                               # (out of memory...) no key: meshed, never taken from old
            continue
        names = [_face_look(c, face_looks) for c in part_hash.palette_of(face_colours[mid])]
        p_lin, p_ang, p_facets = params(mid)
        keys[mid] = part_hash.part_key(blob, quality=quality, lin_rel=p_lin, ang=p_ang, facets=p_facets,
                                       standard=standard[mid], face_colours=face_colours[mid], colour_names=names,
                                       version=CACHE_VERSION)
        if use_helpers:
            blobs[mid] = blob
    t_hash = time.time() - th
    reused: set = set()
    t_compare = time.time()
    old = _old_cache(reuse_dir)
    if old is not None:
        for mid, key in enumerate(keys):
            got = _take_old(old, key) if key else None
            if got is not None:
                res, ax, af, starts, ar, old_bodies = got
                results[mid] = (res, ax, af, None, starts, ar)
                if old_bodies is not None and body_info[mid] is not None:
                    face_body[mid] = old_bodies          # task 0760: already per meshed face
                reused.add(mid)
                blobs[mid] = None
        try:
            old[2].close()
        except Exception:
            pass
        counter[0] = len(reused)
        if reused:
            emit("mesh", 30 + 65 * len(reused) / total, f"{len(reused)} of {total} parts unchanged: kept")

    if not skipped <= reused:
        raise step_revision.Mismatch
    t_compare = time.time() - t_compare
    part_seconds: list = []                     # task 0366: how long each part took to mesh (in a helper or here)

    def store(reply) -> None:
        mid, res, ax, af, err = reply[:5]
        results[mid] = (res, ax, af, err, reply[5] if len(reply) > 5 else [], reply[7] if len(reply) > 7 else [])
        if len(reply) > 8 and body_info[mid] is not None and not simple[mid]:     # task 0760: meshed faces' bodies
            per_face = body_info[mid][0]
            face_body[mid] = [per_face[f] if 0 <= f < len(per_face) else -1 for f in reply[8]]
        if len(reply) > 6:
            part_seconds.append(float(reply[6]))
        counter[0] += 1
        done = counter[0]
        if done % 10 == 1 or done == total:
            emit("mesh", 30 + 65 * done / total, f"Meshing part {done} of {total}{where[0]}")

    used_helpers = 0
    t_copy = 0.0
    if use_helpers and len(mesh_labels) - len(reused) >= 2:
        tc = time.time()
        jobs, pending = [], []
        for mid in range(len(shapes)):
            if mid in reused:
                continue
            try:
                blob = blobs[mid] if blobs[mid] is not None else _part_blob(occ, shapes[mid])
                blobs[mid] = None
                p_lin, p_ang, p_facets = params(mid)
                job = [mid, blob, face_colours[mid], p_lin, p_ang, p_facets, standard[mid]]
                if simple[mid]:
                    job.append(simple[mid])
                jobs.append(job)
            except Exception:                           # (out of memory...) this part is meshed here instead
                pending.append(mid)
        jobs.sort(key=lambda j: -len(j[1]))            # biggest parts first: no core waits at the end
        t_copy = time.time() - tc
        helpers = _Helpers(min(workers, len(jobs)))
        where[0] = f" on {len(helpers.procs)} core{'s' if len(helpers.procs) != 1 else ''}"
        retry = []

        def from_helper(reply) -> None:
            if reply[4] is not None:                    # failed in a helper (e.g. memory while all cores
                retry.append(reply[0])                  # were busy): try it again here, on its own
            else:
                store(reply)

        try:
            lost, left = helpers.run(jobs, from_helper)
            used_helpers = helpers.started
        finally:
            helpers.close()
        del jobs
        for mid, reason in lost:                        # OpenCascade stopped on this part: skip it, keep the rest
            store((mid, None, [], [], f"the mesher stopped on this part ({reason})", []))
        pending = sorted(pending + retry + [job[0] for job in left])   # left: no helper could take these
        where[0] = ""
    else:
        pending = [mid for mid in range(len(mesh_labels)) if mid not in reused]
    del blobs
    for mid in pending:
        axes = _Axes()
        starts: list = []
        nos: list = []
        tp = time.perf_counter()
        try:
            p_lin, p_ang, p_facets = params(mid)
            res = _mesh_shape(occ, shapes[mid], p_lin, p_ang, face_colours[mid], axes=axes, face_starts=starts,
                              facets=p_facets, standard=standard[mid], face_nos=nos)
            res, ax, af, starts, ar = simplify(res, axes.axes, axes.faces, starts, simple[mid], axes.radii)
            store((mid, res, ax, af, None, starts, time.perf_counter() - tp, ar, nos))
        except Exception as exc:  # keep going, report the part
            store((mid, None, [], [], str(exc), [], time.perf_counter() - tp))

    for mid in range(len(mesh_labels)):
        res, ax, af, err, starts, ar = results[mid]
        if err:
            emit("warning", 95, f"Could not mesh {mesh_names[mid]}: {err}")
        meta = {"name": mesh_names[mid], "tris": 0, "palette": [], "bbox": None,
                "axes": ax if res is not None else [], "axis_faces": af if res is not None else [],
                "axis_radii": [round(float(v), 9) for v in ar] if res is not None else []}
        if err:
            meta["failed"] = str(err)[:200]              # task 0983: this part is a hole in the cache (``unread_ids``)
        if keys[mid] and res is not None:
            meta["key"] = keys[mid]
        if simple[mid]:
            meta["simple"] = True                        # task 0342: a fastener the import settings made simple
        if res is not None:
            pos, nrm, tri, tcol, palette = res
            arrays[f"p{mid}"] = pos
            arrays[f"n{mid}"] = nrm
            arrays[f"t{mid}"] = tri
            if palette:
                arrays[f"c{mid}"] = tcol
                names = [_face_look(c, face_looks) for c in palette]
                if any(names):
                    meta["palette_names"] = names        # appearance name of a face colour (Autodesk)
            if len(starts) >= 2 and starts[-1] == len(tri):
                arrays[f"f{mid}"] = np.asarray(starts, dtype=np.int32)
                fb = face_body[mid]
                if fb is not None and len(fb) == len(starts) - 1 and len(set(fb)) >= 2 and min(fb) >= 0 \
                        and not simple[mid]:             # task 0760: which body each face is on, and their names
                    arrays[f"b{mid}"] = np.asarray(fb, dtype=np.int32)
                    meta["bodies"] = _body_names(occ, reader, shapes[mid], body_info[mid])
                    if len(meta["bodies"]) > len(body_info[mid][1]):
                        meta["loose"] = len(body_info[mid][1])     # the loose surfaces: the last one
            meta["tris"] = int(len(tri))
            meta["palette"] = palette
            meta["bbox"] = [pos.min(axis=0).tolist(), pos.max(axis=0).tolist()]
            tri_total += len(tri)
        mesh_meta.append(meta)
    t_mesh = time.time() - t1

    # part colour: a colour set on its occurrence > the colour all its bodies have (task 0759: a body's colour wins over
    # the part's) > own colour > dominant face colour > colour of an enclosing assembly
    for node in nodes:
        bc = body_colour[node["mesh"]] if node["kind"] == "part" else None
        if bc is not None and bc != BODIES and node.get("occ_color") is None:
            node["color"] = bc
        if node["kind"] == "part" and node["color"] is None:
            pal = mesh_meta[node["mesh"]]["palette"]
            key = f"c{node['mesh']}"
            if pal and key in arrays:
                idx = arrays[key]
                if bc == BODIES:                       # task 0759: the colour most of its surface has (not of its
                    node["color"] = pal[_most_area(arrays, node["mesh"], len(pal))]   # triangles: round bolts)
                    continue
                idx = idx[idx >= 0]
                if len(idx):
                    node["color"] = pal[int(np.bincount(idx).argmax())]
        if node["kind"] == "part" and node["color"] is None:
            node["color"] = node.get("inherited_color")
    for node in nodes:
        node.pop("inherited_color", None)
        node.pop("occ_color", None)

    t_hidden, hidden_numbers, candidates = 0.0, {}, []
    if leave.get("hidden"):                     # task 0341: parts hidden inside others (needs the meshes)
        emit("hidden", 95, "Looking for parts hidden inside others")
        th = time.time()
        try:
            candidates, hidden_numbers = _hidden_candidates(nodes, arrays)
        except MemoryError:
            emit("warning", 95, "Not enough memory to look for parts hidden inside others: every part kept")
        t_hidden = time.time() - th
    emit("write", 96, "Writing cache")
    tw = time.time()
    np.savez(os.path.join(out_dir, "meshes.npz"), **arrays)
    t_write = time.time() - tw
    stamp = os.stat(packed.on_disk(path))
    info = {
        "version": CACHE_VERSION,
        "source": os.path.abspath(path),
        "source_size": stamp.st_size,
        "source_mtime": stamp.st_mtime,
        "source_mtime_ns": stamp.st_mtime_ns,
        "quality": quality,
        "units": "m",
        "nodes": nodes,
        "meshes": mesh_meta,
        "leave": leave,                                    # task 0342: the import settings' leave-out options
        "left_out": left_out,
        "skip_not_found": skip_not_found,
        "hidden_candidates": candidates,                 # task 0341: confirmed by the app (blender/hidden_check.py)
        "stats": {
            "unique_parts": len(mesh_meta),
            "placed_parts": n_parts,
            "triangles_unique": int(tri_total),
            "seconds_index": round(index_time, 2),
            "solids_skipped": len(skipped),
            "seconds_read": round(t_read - t_startup, 1),
            "seconds_startup": round(t_startup, 2),
            "seconds_parse": round(t_parse - t_startup, 2),             # task 0366: ReadFile (one core)
            "seconds_transfer": round(t_read - t_parse, 2),  # Transfer: shapes, names, colours, tree (one core)
            "seconds_tree": round(t_tree, 2),               # the walk over the tree: nodes, colours (one core)
            "seconds_material_names": round(t_meta, 2),
            "parts_with_material": sum(1 for n in nodes if n["kind"] == "part" and n.get("material")),
            "seconds_mesh": round(t_mesh, 1),
            "mesh_helpers": used_helpers,
            "seconds_copy": round(t_copy, 1),
            "seconds_hash": round(t_hash, 2),
            "seconds_compare": round(t_compare, 2),
            "seconds_part_total": round(sum(part_seconds), 2),     # task 0366: every part's own meshing time added
            "seconds_biggest_part": round(max(part_seconds, default=0.0), 3),
            "seconds_write": round(t_write, 2),             # meshes.npz
            "parts_reused": len(reused),
            "parts_left_out": len(left_out),               # task 0342
            "seconds_leave_out": round(t_leave, 2),
            "hidden_candidates": len(candidates),           # task 0341: the grid's; the app confirms them
            "seconds_hidden_grid": round(t_hidden, 2),
            "seconds_bodies": round(t_bodies, 3),           # task 0760: counting each part's bodies
            "parts_with_bodies": sum(1 for m in mesh_meta if m.get("bodies")),
            "hidden_cell_mm": hidden_numbers.get("cell_mm", 0.0),
            "seconds_total": round(time.time() - t0 + index_time, 1),
        },
    }
    with open(os.path.join(out_dir, "tree.json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh)
    emit("done", 100, "Import finished", stats=info["stats"])
    return info


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    _no_crash_dialog()
    if argv[:1] == ["--worker"]:
        return worker_main(int(argv[1]))
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("step")
    ap.add_argument("out_dir")
    ap.add_argument("--quality", default="normal", choices=sorted(QUALITY))
    ap.add_argument("--reuse", default="", help="the cache of the revision a model update replaces (task 0324)")
    ap.add_argument("--leave", default="", help="a JSON file: what the import settings leave out (task 0342)")
    ap.add_argument("--preview", action="store_true")
    args = ap.parse_args(argv)
    try:
        leave = None
        if args.leave:
            with open(args.leave, encoding="utf-8") as fh:
                leave = json.load(fh)
        read_step(args.step, args.out_dir, args.quality, reuse_dir=args.reuse or None, leave=leave, preview=args.preview)
    except Exception as exc:
        emit("error", 100, str(exc))
        return 1
    # the cache is written and closed, the helpers are gone: end now instead of freeing OpenCascade's document object
    # by object (about 3 s on 11,000 parts, task 0324)
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)


if __name__ == "__main__":
    sys.exit(main())
