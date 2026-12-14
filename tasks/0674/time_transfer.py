"""Task 0674: the reader's one-core stages (parse, transfer) with OpenCascade's switches the app does not set today.

    ~/venv/bin/python tasks/0674/time_transfer.py <step> <variant> [<out.jsonl>]

variant:
  app     = as ``step_reader._read_step`` today (colour + names on, layers + props off, the rest OpenCascade's default)
  lean    = + GD&T, materials, views and metadata off (the app reads none of them; it reads material names from the file
            text itself, ``step_meta``)
  nofix   = lean + no shape healing in the transfer (``read.step.sequence`` pointed at an empty sequence)
  nocolour / noname / bare = colours off / names off / both off (to see what the assembly bookkeeping costs)
  plain   = STEPControl_Reader.TransferRoots: the assembly as one compound, no XCAF document
  split4  = 0301 #2 redone: 4 processes each parse the whole file and transfer a quarter of the root's parts
            (``STEPControl_Reader.TransferOne`` of each part's shape representation) – the shapes only, no names / tree
One process per run (fresh memory); prints and appends one JSON line: parse s, transfer s, shapes, peak MB.
"""
from __future__ import annotations

import json
import os
import resource
import sys
import time


def peak_mb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def caf(path: str, variant: str) -> dict:
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.Interface import Interface_Static
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDocStd import TDocStd_Document
    from OCP.XCAFApp import XCAFApp_Application
    from OCP.XCAFDoc import XCAFDoc_DocumentTool
    from OCP.collections import Sequence_TDF_Label

    t0 = time.perf_counter()
    app = XCAFApp_Application.GetApplication_s()
    doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    app.InitDocument(doc)
    r = STEPCAFControl_Reader()
    r.SetColorMode(variant not in ("nocolour", "bare"))
    r.SetNameMode(variant not in ("noname", "bare"))
    r.SetLayerMode(False)
    r.SetPropsMode(False)
    if variant in ("lean", "nofix"):
        r.SetGDTMode(False)
        r.SetMatMode(False)
        r.SetViewMode(False)
        r.SetMetaMode(False)
    if variant == "nofix":
        Interface_Static.SetCVal_s("read.step.sequence", "NoSuchSequence")
    seq = Interface_Static.CVal_s("read.step.sequence")
    if r.ReadFile(path) != IFSelect_RetDone:
        raise RuntimeError("read failed")
    t1 = time.perf_counter()
    if not r.Transfer(doc):
        raise RuntimeError("transfer failed")
    t2 = time.perf_counter()
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    labs = Sequence_TDF_Label()
    st.GetShapes(labs)
    return {"parse s": round(t1 - t0, 2), "transfer s": round(t2 - t1, 2), "labels": labs.Length(),
            "sequence": seq}


def plain(path: str) -> dict:
    """STEPControl_Reader.TransferRoots: the whole assembly as one compound with its placements, no XCAF document."""
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPControl import STEPControl_Reader

    t0 = time.perf_counter()
    r = STEPControl_Reader()
    if r.ReadFile(path) != IFSelect_RetDone:
        raise RuntimeError("read failed")
    t1 = time.perf_counter()
    r.TransferRoots()
    t2 = time.perf_counter()
    return {"parse s": round(t1 - t0, 2), "transfer s": round(t2 - t1, 2), "shapes": r.NbShapes()}


def split_child(path: str, k: int, n: int) -> dict:
    """Parse the whole file, transfer every n-th shape representation from k on (STEPControl_Reader.TransferOne)."""
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPControl import STEPControl_Reader

    t0 = time.perf_counter()
    r = STEPControl_Reader()
    if r.ReadFile(path) != IFSelect_RetDone:
        raise RuntimeError("read failed")
    t1 = time.perf_counter()
    model = r.WS().Model()
    want = []
    for i in range(1, model.NbEntities() + 1):
        ent = model.Value(i)
        if ent.DynamicType().Name() in ("StepShape_AdvancedBrepShapeRepresentation",
                                        "StepShape_ManifoldSurfaceShapeRepresentation",
                                        "StepShape_FacetedBrepShapeRepresentation"):
            want.append(i)
    mine = want[k::n]
    for i in mine:
        r.TransferOne(i)
    t2 = time.perf_counter()
    return {"k": k, "parse s": round(t1 - t0, 2), "transfer s": round(t2 - t1, 2), "reps": len(mine),
            "reps all": len(want), "shapes": r.NbShapes(), "peak MB": round(peak_mb())}


def main() -> int:
    path, variant = sys.argv[1], sys.argv[2]
    out = sys.argv[3] if len(sys.argv) > 3 else ""
    if variant.startswith("child"):
        _c, k, n = variant.split(":")
        print(json.dumps(split_child(path, int(k), int(n))), flush=True)
        return 0
    t = time.perf_counter()
    if variant.startswith("split"):
        import subprocess
        n = int(variant[5:])
        procs = [subprocess.Popen([sys.executable, "-I", os.path.abspath(__file__), path, f"child:{k}:{n}"],
                                  stdout=subprocess.PIPE, text=True) for k in range(n)]
        kids = [json.loads(p.communicate()[0].strip().splitlines()[-1]) for p in procs]
        res = {"children": kids, "wall s": round(time.perf_counter() - t, 2),
               "peak MB (sum of children)": sum(c["peak MB"] for c in kids)}
    elif variant == "plain":
        res = plain(path)
        res["peak MB"] = round(peak_mb())
    else:
        res = caf(path, variant)
        res["peak MB"] = round(peak_mb())
    res.update(step=os.path.basename(path), variant=variant, cores=len(os.sched_getaffinity(0)))
    line = json.dumps(res)
    print(line, flush=True)
    if out:
        with open(out, "a") as fh:
            fh.write(line + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
