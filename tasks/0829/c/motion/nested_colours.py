"""0759: colours on nested compounds, shells and moved copies of one body inside ONE part."""
import sys, os
R = "/home/user/CAD-render-animation"; sys.path[:0] = [R, R + "/tools"]
import numpy as np
import make_test_composite as M
from OCP.TopLoc import TopLoc_Location
from OCP.gp import gp_Trsf, gp_Vec
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString as X
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.TDataStd import TDataStd_Name
from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
from OCP.STEPControl import STEPControl_StepModelType
from fresing_render.importer import step_reader
TMP = "/tmp/claude-0/s/023091025020/scratchpad/motion"
RED, BLUE, GREEN, GREY = (1, 0, 0), (0, 0, 1), (0, 1, 0), (.5, .5, .5)
def at(s, x):
    t = gp_Trsf(); t.SetTranslation(gp_Vec(x, 0, 0)); return s.Moved(TopLoc_Location(t))
def shell(s): return TopExp_Explorer(s, TopAbs_SHELL).Current()
cases = {}
a, b, c = M.box(0, 0, 0, 10, 10, 10), M.box(20, 0, 0, 10, 10, 10), M.box(40, 0, 0, 10, 10, 10)
inner = M.compound([a, b]); outer = M.compound([inner, c])
cases["INNER COMPOUND RED, C BLUE"] = (outer, None, [(inner, RED), (c, BLUE)], "R R B")
a2, b2, c2 = [M.box(x, 0, 0, 10, 10, 11) for x in (0, 20, 40)]; in2 = M.compound([a2, b2]); in3 = M.compound([in2, c2]); d2 = M.box(60, 0, 0, 10, 10, 11); o2 = M.compound([in3, d2])
cases["MIDDLE GREY, INNER RED, D BLUE"] = (o2, None, [(in3, GREY), (in2, RED), (d2, BLUE)], "R R g B")
s = M.box(0, 0, 0, 10, 10, 12); o4 = M.compound([s, at(s, 20), at(s, 40)])
cases["ONE BODY 3 PLACES R G B"] = (o4, None, [(s, RED), (at(s, 20), GREEN), (at(s, 40), BLUE)], "R G B")
e, f = M.box(0, 0, 0, 10, 10, 13), M.box(20, 0, 0, 10, 10, 13)
cases["SHELL RED INSIDE SOLID BLUE"] = (M.compound([e, f]), None, [(e, BLUE), (shell(e), RED), (f, GREEN)], "R G")
g, h = M.box(0, 0, 0, 10, 10, 14), M.box(20, 0, 0, 10, 10, 14)
cases["PART GREY, ONE BODY RED"] = (M.compound([g, h]), GREY, [(g, RED)], "R g")
doc = TDocStd_Document(X("x")); st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
q = lambda k: Quantity_Color(*map(float, k), Quantity_TOC_sRGB); S = XCAFDoc_ColorType.XCAFDoc_ColorSurf
for n, (sh, rgb, bodies, _w) in cases.items():
    lab = st.AddShape(sh, False); TDataStd_Name.Set_s(lab, X(n))
    if rgb: ct.SetColor(lab, q(rgb), S)
    for bd, k in bodies: 
        l = st.AddSubShape(lab, bd)
        if l.IsNull(): print("   (writer: no sub-shape label for", n, k, ")"); continue
        ct.SetColor(l, q(k), S)
from OCP.XSControl import XSControl_WorkSession
w = STEPCAFControl_Writer(); w.SetColorMode(True); w.SetNameMode(True); w.Transfer(doc, STEPControl_StepModelType.STEPControl_AsIs); p = os.path.join(TMP, "nested.step"); w.Write(p)
out = os.path.join(TMP, "nested_out"); os.makedirs(out, exist_ok=True)
info = step_reader.read_step(p, out, "normal", workers=0); A = dict(np.load(os.path.join(out, "meshes.npz")))
def word(k): return "-" if k is None else {(1, 0, 0): "R", (0, 0, 1): "B", (0, 1, 0): "G"}.get(tuple(round(x) for x in k), "g") if max(k) - min(k) > .2 else "g"
for nd in info["nodes"]:
    if nd["kind"] != "part": continue
    m = nd["mesh"]; P, T, C = A[f"p{m}"] * 1000, A[f"t{m}"], A.get(f"c{m}"); x = P[T].mean(axis=1)[:, 0]; pal = info["meshes"][m]["palette"]
    got = {}
    for i, v in enumerate(x): got.setdefault(int(v // 20), set()).add(word(pal[int(C[i])] if C is not None and C[i] >= 0 else nd["color"]))
    print(nd["name"], "| want", cases.get(nd["name"], ("", "", "", "?"))[3], "| got", " ".join("/".join(sorted(got[k])) for k in sorted(got)))
import re; t = open(p).read(); print("STYLED_ITEMs", t.count("STYLED_ITEM"))
