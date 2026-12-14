"""Task 0674: the invented test models of the import study, written at run time (nothing of them is committed).

    ~/venv/bin/python tasks/0674/make_models.py <out folder> stress|ship25k|ship100k|nurbs200 ...

stress    = PC check Stress's topside (pccheck/stress_scene.py, 11,228 placed / 1,995 unique parts, ~206 MB)
ship25k   = study 0465's work vessel at 25k (pccheck/stress_ship.py --size 25k, ~132 MB)
ship100k  = the same at 100k (~379 MB)
nurbs200  = the Heavy machine's maker at 4 x (2,400 unique / 12,000 placed) with every unique part turned into
            B-spline faces – the kind of file a CAD program writes for fillets and free forms; ~190 MB, about the
            owner's own files (~211 MB) in size. Study 0301's "Big" + "Heavy as B-splines" put together.
All invented: boxes, tubes, plates, a made-up ship. No real design, no maker's name.
"""

from __future__ import annotations

import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
PCC = os.path.join(REPO, "fresing_render", "pccheck")
sys.path.insert(0, PCC)


def to_nurbs(src: str, dst: str) -> dict:
    """Read ``src``, turn every unique part's shape into B-splines, write ``dst`` (names, colours, tree kept)."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_NurbsConvert
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPCAFControl import STEPCAFControl_Reader, STEPCAFControl_Writer
    from OCP.STEPControl import STEPControl_StepModelType
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDocStd import TDocStd_Document
    from OCP.collections import Sequence_TDF_Label as TDF_LabelSequence
    from OCP.XCAFApp import XCAFApp_Application
    from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool

    app = XCAFApp_Application.GetApplication_s()
    doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    app.InitDocument(doc)
    r = STEPCAFControl_Reader()
    r.SetColorMode(True)
    r.SetNameMode(True)
    if r.ReadFile(src) != IFSelect_RetDone or not r.Transfer(doc):
        raise RuntimeError("read failed")
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    labels = TDF_LabelSequence()
    st.GetShapes(labels)
    n = 0
    for i in range(1, labels.Length() + 1):
        lab = labels.Value(i)
        if XCAFDoc_ShapeTool.IsAssembly_s(lab) or not XCAFDoc_ShapeTool.IsSimpleShape_s(lab):
            continue
        shape = XCAFDoc_ShapeTool.GetShape_s(lab)
        st.SetShape(lab, BRepBuilderAPI_NurbsConvert(shape, True).Shape())
        n += 1
    st.UpdateAssemblies()
    w = STEPCAFControl_Writer()
    w.SetColorMode(True)
    w.SetNameMode(True)
    w.Transfer(doc, STEPControl_StepModelType.STEPControl_AsIs)
    if w.Write(dst) != IFSelect_RetDone:
        raise RuntimeError("write failed")
    return {"converted": n}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    out = argv[0]
    os.makedirs(out, exist_ok=True)
    for name in argv[1:]:
        t = time.time()
        path = os.path.join(out, name + ".step")
        if name == "stress":
            import stress_scene
            info = stress_scene.build(path)
        elif name in ("ship25k", "ship100k"):
            import stress_ship
            info = stress_ship.build(path, name[4:])
        elif name == "nurbs200":
            import heavy_scene
            plain = os.path.join(out, "_big_plain.step")
            heavy_scene.build(plain, 2400, 12000, seed=11)
            info = to_nurbs(plain, path)
            os.remove(plain)
        else:
            raise SystemExit(f"unknown model {name}")
        print(name, {k: v for k, v in (info or {}).items() if not isinstance(v, (list, dict))},
              f"{os.path.getsize(path) / 1e6:.1f} MB", f"{time.time() - t:.1f} s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
