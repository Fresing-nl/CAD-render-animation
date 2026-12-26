"""Study 0571: reading the floor plan back – the measurements of the report's "Floor plan" table.

    PYTHONPATH=<ezdxf + pypdfium2> python3 plan_read.py PLAN_DIR OUT_JSON

1. the own DXF reader (dxf_read.py) against ezdxf on the R12 file the app's writer made, and on an R2018 copy with
   LWPOLYLINEs, arcs as bulges and the doors as a BLOCK placed by INSERT (written by ezdxf, as AutoCAD would);
2. walls straight from the wall layer (trace.walls_from_lines + corners) against the truth (layout.py);
3. the two-click scale on the "phone photo" (turned 1.3°): clicks 2 px off, the corners' error in mm;
4. PDF: pypdfium2 renders the page (150 / 300 dpi), and its vector paths (for snapping, as from a DXF);
5. file sizes of what a project would pack.
"""

from __future__ import annotations

import io
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dxf_read  # noqa: E402
import layout as L  # noqa: E402
import plan_trace as trace  # noqa: E402


def seg_len(segs):
    return sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in segs)


def ezdxf_segments(doc):
    """Every line piece ezdxf sees in modelspace (blocks exploded, arcs flattened), metres."""
    from ezdxf import path as ezpath
    unit = {4: 0.001, 6: 1.0, 5: 0.01}.get(doc.header.get("$INSUNITS", 4), 0.001)
    out = []

    def take(e, layer=None):
        t = e.dxftype()
        lay = layer if (layer and e.dxf.layer == "0") else e.dxf.layer
        if t == "INSERT":
            for v in e.virtual_entities():
                take(v, lay)
            return
        if t in ("LINE", "LWPOLYLINE", "POLYLINE", "ARC", "CIRCLE"):
            p = ezpath.make_path(e)
            pts = list(p.flattening(0.002 / unit))
            for a, b in zip(pts[:-1], pts[1:]):
                out.append((lay, a.x * unit, a.y * unit, b.x * unit, b.y * unit))
    for e in doc.modelspace():
        take(e)
    return out


def make_r2018(src_drawing, path):
    """The same plan as AutoCAD 2018 would save it: LWPOLYLINEs, door swings as a block 'DOOR' placed by INSERT."""
    import ezdxf
    doc = ezdxf.new("R2018", setup=True)
    doc.header["$INSUNITS"] = 4
    for name in sorted(src_drawing.layers):
        if name not in doc.layers:
            doc.layers.add(name)
    blk = doc.blocks.new("DOOR_900")                 # a 0.9 m door leaf + swing, drawn at 1:1 in mm
    blk.add_line((0, 0), (0, 900), dxfattribs={"layer": "0"})
    blk.add_arc((0, 0), 900, 0, 90, dxfattribs={"layer": "0"})
    msp = doc.modelspace()
    n_poly = 0
    for lay in sorted(src_drawing.layers):
        segs = src_drawing.on(lay)
        if lay == "A-DOOR":
            continue
        # chain consecutive segments into polylines (as the writer made them)
        chain = []
        for s in segs:
            p0, p1 = (s[1] * 1000, s[2] * 1000), (s[3] * 1000, s[4] * 1000)
            if chain and math.hypot(chain[-1][0] - p0[0], chain[-1][1] - p0[1]) < 1e-6:
                chain.append(p1)
            else:
                if len(chain) > 1:
                    msp.add_lwpolyline(chain, dxfattribs={"layer": lay})
                    n_poly += 1
                chain = [p0, p1]
        if len(chain) > 1:
            msp.add_lwpolyline(chain, dxfattribs={"layer": lay})
            n_poly += 1
    inserts = [((20.5 - 0.5) * 1000, 150, 0.0, 1.111), ((38.0 - 0.5) * 1000, 150, 0.0, 1.111),
               ((4.0 - 1.0) * 1000 + 0, 21850, 180.0, 1.111), (26100, 3000, 90.0, 1.111), (26100, 5000, 270.0, 1.111)]
    for x, y, rot, sc in inserts:
        msp.add_blockref("DOOR_900", (x, y), dxfattribs={"layer": "A-DOOR", "rotation": rot, "xscale": sc,
                                                          "yscale": sc})
    doc.saveas(path)
    return n_poly, len(inserts)


def main(plan_dir, out_json):
    res = {}
    r12 = os.path.join(plan_dir, "workshop_plan.dxf")
    # 1 own reader vs ezdxf --------------------------------------------------------------------------------------------
    t = time.perf_counter()
    own = dxf_read.read(r12)
    res["own_r12"] = {"s": round(time.perf_counter() - t, 4), "segments": len(own.segments),
                      "length_m": round(seg_len(own.segments), 3), "skipped": own.skipped, "unit": own.unit}
    t = time.perf_counter()
    import ezdxf
    res["ezdxf_import_s"] = round(time.perf_counter() - t, 3)
    t = time.perf_counter()
    doc = ezdxf.readfile(r12)
    ez = ezdxf_segments(doc)
    res["ezdxf_r12"] = {"s": round(time.perf_counter() - t, 4), "segments": len(ez), "length_m": round(seg_len(ez), 3)}
    r18 = os.path.join(plan_dir, "workshop_plan_r2018.dxf")
    res["r2018_made"] = make_r2018(own, r18)
    t = time.perf_counter()
    own18 = dxf_read.read(r18)
    res["own_r2018"] = {"s": round(time.perf_counter() - t, 4), "segments": len(own18.segments),
                        "length_m": round(seg_len(own18.segments), 3), "skipped": own18.skipped}
    t = time.perf_counter()
    ez18 = ezdxf_segments(ezdxf.readfile(r18))
    res["ezdxf_r2018"] = {"s": round(time.perf_counter() - t, 4), "segments": len(ez18),
                          "length_m": round(seg_len(ez18), 3)}
    # the door blocks: same lengths both ways?
    res["door_blocks_length"] = {"own": round(seg_len(own18.on("A-DOOR")), 3),
                                 "ezdxf": round(seg_len([s for s in ez18 if s[0] == "A-DOOR"]), 3),
                                 "expected": round(5 * 1.0 * (1 + math.pi / 2), 3)}
    # a bigger plan: the same drawing 40 times side by side (a site plan with many halls)
    big = open(r12).read()
    t = time.perf_counter()
    for _ in range(40):
        dxf_read.read_text(big)
    res["own_40x_s"] = round(time.perf_counter() - t, 3)
    # 2 walls from the wall layer ---------------------------------------------------------------------------------------
    t = time.perf_counter()
    walls, gaps = trace.walls_from_lines(own.on("A-WALL"))
    nodes, ws = trace.corners(walls)
    res["walls_from_layer"] = {"s": round(time.perf_counter() - t, 4), "centre_lines": len(walls), "gaps": len(gaps),
                               "nodes": len(nodes), "walls": len(ws)}
    truth = {k: np.array(v) for k, v in L.NODES.items()}
    errs, match = [], {}
    for k, p in truth.items():
        dd = [np.linalg.norm(q - p) for q in nodes]
        i = int(np.argmin(dd))
        errs.append(dd[i])
        match[k] = i
    res["walls_from_layer"]["corner_error_mm"] = round(1000 * max(errs), 2)
    want = {frozenset((match[a], match[b])): t_ for a, b, t_ in L.WALLS}
    got = {frozenset((i, j)): t_ for i, j, t_ in ws}
    res["walls_from_layer"]["walls_right"] = sum(1 for k in want if k in got and abs(got[k] - want[k]) < 0.005)
    res["walls_from_layer"]["walls_truth"] = len(want)
    res["walls_from_layer"]["extra_walls"] = len([k for k in got if k not in want])
    gl = sorted(round(float(np.linalg.norm(b - a)), 2) for a, b in gaps)
    res["walls_from_layer"]["gap_widths_m"] = gl
    res["openings_truth_floor_level"] = sorted(round(o[3], 2) for o in L.OPENINGS if o[5] == 0.0)
    # snapping a click 0.12 m off a corner (about 3 px on screen at a whole-hall view)
    k, q = trace.snap(own.segments, (26.1 + 0.08, 0.15 + 0.09), 0.2)
    res["snap"] = {"kind": k, "point": [round(float(v), 3) for v in q]}
    # 3 two-click scale on the photo -----------------------------------------------------------------------------------
    tr = json.load(open(os.path.join(plan_dir, "plan_truth.json")))
    from PIL import Image
    clean = Image.open(os.path.join(plan_dir, "workshop_plan_150dpi.png"))
    W0, H0 = clean.size
    W1, H1 = tr["photo_size"]
    ang = math.radians(tr["turn_deg"])        # PIL turns counter-clockwise on screen

    def photo_px(p):
        x, y = p[0] - W0 / 2, p[1] - H0 / 2
        # screen y down: a CCW turn on screen is (x, y) -> (x cos + y sin, -x sin + y cos)
        return (x * math.cos(ang) + y * math.sin(ang) + W1 / 2, -x * math.sin(ang) + y * math.cos(ang) + H1 / 2)
    px = tr["dpi"] / 25.4
    S = 1000.0 / 125.0
    O = (55.0, 75.0)

    def clean_px(xm, ym):
        X, Y = O[0] + xm * S, O[1] + ym * S
        return X * px, (tr["page_mm"][1] - Y) * px
    res["photo_clicks_ideal"] = {"a": photo_px(tr["a"]), "b": photo_px(tr["b"]), "distance_m": tr["distance_m"],
                                 "a_m": (-0.15, -5.15), "size": [W1, H1]}
    rng = np.random.default_rng(1)
    rows = []
    for trial in range(20):
        a = np.array(photo_px(tr["a"])) + rng.uniform(-2, 2, 2)
        b = np.array(photo_px(tr["b"])) + rng.uniform(-2, 2, 2)
        sc = trace.Scale(tuple(a), tuple(b), tr["distance_m"])
        err = []
        for k, p in L.NODES.items():
            c = np.array(photo_px(clean_px(*p))) + rng.uniform(-2, 2, 2)      # the user's click on that corner
            got = sc.to_floor(tuple(c), align=True, origin_m=(-0.15, -5.15))
            err.append(np.linalg.norm(got - np.array(p)))
        rows.append((sc.m_per_px, sc.turn_deg, max(err)))
    res["two_clicks"] = {"m_per_px_true": round(1 / (px * S), 5),
                         "m_per_px": [round(min(r[0] for r in rows), 5), round(max(r[0] for r in rows), 5)],
                         "turn_found_deg": [round(min(r[1] for r in rows), 3), round(max(r[1] for r in rows), 3)],
                         "corner_error_mm_max": round(1000 * max(r[2] for r in rows), 1),
                         "corner_error_mm_median": round(1000 * float(np.median([r[2] for r in rows])), 1),
                         "pixel_mm": round(1000 / (px * S), 1)}
    # 4 PDF -------------------------------------------------------------------------------------------------------------
    import pypdfium2 as pdfium
    import pypdfium2.raw as R
    p_pdf = os.path.join(plan_dir, "workshop_plan.pdf")
    t = time.perf_counter()
    doc = pdfium.PdfDocument(p_pdf)
    page = doc[0]
    res["pdf_open_s"] = round(time.perf_counter() - t, 4)
    for dpi in (150, 300):
        t = time.perf_counter()
        im = page.render(scale=dpi / 72.0).to_pil()
        res[f"pdf_render_{dpi}dpi"] = {"s": round(time.perf_counter() - t, 3), "px": im.size}
        buf = io.BytesIO()
        im.convert("L").save(buf, "PNG", optimize=True)
        res[f"pdf_render_{dpi}dpi"]["png_kb"] = round(len(buf.getvalue()) / 1024)
    t = time.perf_counter()
    n_paths, n_segs = 0, 0
    for obj in page.get_objects(filter=[R.FPDF_PAGEOBJ_PATH]):
        n_paths += 1
        n_segs += R.FPDFPath_CountSegments(obj.raw)
    res["pdf_vector"] = {"paths": n_paths, "segments": n_segs, "s": round(time.perf_counter() - t, 4)}
    # 5 sizes ----------------------------------------------------------------------------------------------------------
    ph = Image.open(os.path.join(plan_dir, "workshop_plan_photo.png"))
    buf = io.BytesIO()
    ph.convert("L").save(buf, "JPEG", quality=85)
    res["sizes_kb"] = {f: round(os.path.getsize(os.path.join(plan_dir, f)) / 1024) for f in os.listdir(plan_dir)
                       if f.startswith("workshop_plan")}
    res["sizes_kb"]["photo_as_jpeg_q85"] = round(len(buf.getvalue()) / 1024)
    with open(out_json, "w") as f:
        json.dump(res, f, indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
