"""Reads a maker's side, front or top view out of a data sheet (a PDF drawn with lines) in millimetres (task 0891f, round 2).

    ~/venv/bin/python tools/sheet_trace.py <folder>/l20:6 50 10 92 29 3200 61.0,70.9 <out> [flip]

page 6 of l20.pdf; the window 50 10 92 29 in % of the page from its top left corner; 3200 mm lie between 61.0 % and 70.9 % of the page's width (its wheelbase).
Writes <out>.json ([{fill, stroke, pts: [[x, z] ...]}], x = 0 at the first of the two, z = 0 at the lowest point of the window) and <out>.png with a grid of 500 mm.
Sheets and what comes out of them stay outside this repository: only the numbers we draw from go into a look's table."""
import json, sys, ctypes
import numpy as np, pypdfium2 as p, pypdfium2.raw as r
from PIL import Image, ImageDraw

def paths(f, n):
    d = p.PdfDocument(f + ".pdf"); pg = d[n - 1]; W, H = pg.get_size(); out = []
    def matrix(o):
        m = r.FS_MATRIX(); r.FPDFPageObj_GetMatrix(o, m); return np.array([[m.a, m.c, m.e], [m.b, m.d, m.f], [0, 0, 1]])
    def go(o, M):
        t = r.FPDFPageObj_GetType(o); A = M @ matrix(o)
        if t == r.FPDF_PAGEOBJ_FORM:
            for i in range(r.FPDFFormObj_CountObjects(o)): go(r.FPDFFormObj_GetObject(o, i), A)
        if t != r.FPDF_PAGEOBJ_PATH: return
        c = [ctypes.c_uint() for _ in range(4)]; r.FPDFPageObj_GetFillColor(o, *c); fc = tuple(q.value for q in c[:3])
        r.FPDFPageObj_GetStrokeColor(o, *c); sc = tuple(q.value for q in c[:3])
        fm, st = ctypes.c_int(), ctypes.c_int(); r.FPDFPath_GetDrawMode(o, fm, st)
        sub, cur, bez = [], [], []
        for i in range(r.FPDFPath_CountSegments(o)):
            s = r.FPDFPath_GetPathSegment(o, i); x, y = ctypes.c_float(), ctypes.c_float(); r.FPDFPathSegment_GetPoint(s, x, y)
            q = (A @ [x.value, y.value, 1])[:2]; k = r.FPDFPathSegment_GetType(s)
            if k == r.FPDF_SEGMENT_MOVETO:
                if len(cur) > 1: sub.append(cur)
                cur = [q]
            elif k == r.FPDF_SEGMENT_LINETO: cur.append(q)
            else:
                bez.append(q)
                if len(bez) == 3:
                    a = cur[-1]; u = np.linspace(0, 1, 9)[1:, None]
                    cur += list((1-u)**3*a + 3*(1-u)**2*u*bez[0] + 3*(1-u)*u*u*bez[1] + u**3*bez[2]); bez = []
            if r.FPDFPathSegment_GetClose(s) and cur: cur.append(cur[0])
        if len(cur) > 1: sub.append(cur)
        for q in sub: out.append((fc if fm.value else None, sc if st.value else None, np.array(q)))
    for i in range(r.FPDFPage_CountObjects(pg.raw)): go(r.FPDFPage_GetObject(pg.raw, i), np.eye(3))
    return out, W, H

if __name__ == "__main__":
    f, n = sys.argv[1].split(":"); x0, y0, x1, y1, mm = map(float, sys.argv[2:7]); a, b = map(float, sys.argv[7].split(",")); flip = "flip" in sys.argv; name = sys.argv[8]
    P, W, H = paths(f, int(n)); s = mm / (abs(b - a) / 100 * W); keep = []
    for fc, sc, q in P:
        u = np.stack([q[:, 0] / W * 100, 100 - q[:, 1] / H * 100], 1)
        if (u.min(0) >= [x0, y0]).all() and (u.max(0) <= [x1, y1]).all(): keep.append((fc, sc, np.stack([(q[:, 0] - a / 100 * W) * s * (-1 if flip else 1), q[:, 1] * s], 1)))
    lo = min(q[:, 1].min() for _, _, q in keep)
    J = [{"fill": fc, "stroke": sc, "pts": [[round(float(x)), round(float(z - lo))] for x, z in q]} for fc, sc, q in keep]; json.dump(J, open(name + ".json", "w"))
    A = np.concatenate([np.array(j["pts"]) for j in J]); mn, mx = A.min(0), A.max(0); k = 1700 / (mx - mn).max(); im = Image.new("RGB", tuple(int(v) + 40 for v in (mx - mn) * k), "white"); D = ImageDraw.Draw(im)
    T = lambda q: [(20 + (x - mn[0]) * k, im.height - 20 - (z - mn[1]) * k) for x, z in q]
    for j in J:
        t = T(j["pts"])
        if j["fill"] and len(t) > 2: D.polygon(t, fill=tuple(j["fill"]))
        if j["stroke"] and len(t) > 1: D.line(t, fill=tuple(j["stroke"]) if sum(j["stroke"]) < 700 else (150,150,150), width=1)
    for g in range(int(mn[0] // 500) * 500, int(mx[0]) + 1, 500): D.line(T([(g, mn[1]), (g, mx[1])]), fill=(80, 130, 255)); D.text(T([(g, mn[1])])[0], str(g), fill="blue")
    for g in range(0, int(mx[1]) + 1, 500): D.line(T([(mn[0], g), (mx[0], g)]), fill=(80, 130, 255)); D.text(T([(mn[0], g)])[0], str(g), fill="blue")
    im.save(name + ".png"); print(name, len(J), "paths", mn, mx, f"{s:.2f} mm/pt")
