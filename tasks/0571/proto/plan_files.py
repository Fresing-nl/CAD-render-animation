"""Study 0571: write the invented workshop's floor plan as a user would bring it – DXF (an architect's file), PDF (a
drawing someone mailed) and a picture (a phone photo / scan of a paper plan: turned, a little blurred, grey paper).

    python3 plan_files.py OUT_DIR

DXF and PDF are written with the app's own writers (``core/dxf.py`` R12, ``core/pdf.py``, task 0412) – millimetres,
walls as double lines with gaps at the openings (as architects draw them), doors with their swing, windows, the column
grid, dimensions, room names, machines. The picture is the PDF page rendered by pypdfium2 at 150 dpi, then turned 1.3°,
blurred and put on grey paper (``scan``).
"""

from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, REPO)

import layout as L  # noqa: E402
import workshop as W  # noqa: E402
from fresing_render.core import dxf, pdf  # noqa: E402

MM = 1000.0
LAYERS = {"A-WALL": (7,), "A-DOOR": (3,), "A-GLAZ": (4,), "S-COLS": (1,), "S-GRID": (8, "CENTER"), "A-DIMS": (2,),
          "A-TEXT": (7,), "A-CRANE": (6, "DASHED"), "E-MACH": (5,), "A-MARK": (30,)}


def drawing(plan: W.Plan) -> list:
    """The plan as plain primitives in metres: (kind, layer, data)."""
    out = []
    for w in plan.walls:
        for poly, z0, z1 in W.pieces(plan, w):
            if z0 < 1e-6:                                  # cut at floor level: what a plan shows
                out.append(("poly", "A-WALL", poly))
        # windows: two thin lines in the wall
        a, b = plan.P(w[0]), plan.P(w[1])
        d = (b - a) / np.linalg.norm(b - a)
        n = np.array([-d[1], d[0]])
        for o in plan.openings:
            if set(o.wall) != {w[0], w[1]} or o.kind != "window":
                continue
            c = a + d * (o.at if o.wall[0] == w[0] else np.linalg.norm(b - a) - o.at)
            for off in (-0.04, 0.04):
                out.append(("line", "A-GLAZ", (tuple(c - d * o.width / 2 + n * off), tuple(c + d * o.width / 2 + n * off))))
            if o.sill > 2.5:
                out.append(("text", "A-TEXT", (tuple(c + n * 0.45), "HIGH WINDOW", 0.25)))
    for v in plan.nodes:
        poly = plan.corners(v)["poly"]
        if len(poly) >= 3:
            out.append(("poly", "A-WALL", [tuple(map(float, p)) for p in poly]))
    for o in plan.openings:
        if o.kind == "window":
            continue
        a, b = plan.P(o.wall[0]), plan.P(o.wall[1])
        d = (b - a) / np.linalg.norm(b - a)
        n = np.array([-d[1], d[0]])
        c = a + d * o.at
        w = plan.wall_of(*o.wall)
        side = W._inner_side(plan, w, c, n)
        if o.kind in ("door", "double"):
            leaves = [(-o.width / 2, o.width)] if o.kind == "door" else [(-o.width / 2, o.width / 2),
                                                                         (o.width / 2, -o.width / 2)]
            for s0, lw in leaves:
                h = c + d * s0 + n * side * w[2] / 2
                tip = h + n * side * abs(lw)
                out.append(("line", "A-DOOR", (tuple(h), tuple(tip))))
                a0 = math.degrees(math.atan2(*(n * side)[::-1]))
                a1 = math.degrees(math.atan2(*(d * np.sign(lw))[::-1]))
                lo, hi = (a1, a0) if (a0 - a1) % 360 < 180 else (a0, a1)
                out.append(("arc", "A-DOOR", (tuple(h), abs(lw), lo, hi)))
        else:                                              # roller / sectional: dashed line + label inside
            p0 = c - d * o.width / 2 + n * side * (w[2] / 2 + 0.15)
            p1 = c + d * o.width / 2 + n * side * (w[2] / 2 + 0.15)
            out.append(("line", "A-DOOR", (tuple(p0), tuple(p1))))
            lab = f"{'ROLLER' if o.kind == 'roller' else 'SECTIONAL'} DOOR {o.width:.1f} x {o.height:.1f}"
            out.append(("text", "A-TEXT", (tuple(c + n * side * 1.0 - d * 1.6), lab, 0.25)))
    for x, y, s, _h in plan.columns:
        out.append(("poly", "S-COLS", [(x - s / 2, y - s / 2), (x + s / 2, y - s / 2), (x + s / 2, y + s / 2),
                                       (x - s / 2, y + s / 2)]))
    for i, x in enumerate(L.RUNWAY_X):
        out.append(("line", "S-GRID", ((x, -2.5), (x, 24.5))))
        out.append(("circle", "S-GRID", ((x, -3.1), 0.5)))
        out.append(("text", "A-TEXT", ((x - 0.15, -3.3), str(i + 1), 0.4)))
    for j, y in enumerate(L.COL_Y):
        out.append(("line", "S-GRID", ((-2.5, y), (28.0, y))))
        out.append(("circle", "S-GRID", ((-3.1, y), 0.5)))
        out.append(("text", "A-TEXT", ((-3.25, y - 0.2), "AB"[j], 0.4)))
    # crane runway (dashed), crane symbol
    cr = L.CRANE
    for y in cr["rails_y"]:
        out.append(("line", "A-CRANE", ((cr["x0"], y), (cr["x1"], y))))
    out.append(("text", "A-TEXT", ((9.0, 18.4), "OVERHEAD CRANE 10 t - SPAN 20.9 m - RAIL +7.00", 0.3)))
    # mezzanine outline (dashed) and stairs
    m = L.MEZZANINE
    out.append(("poly", "A-CRANE", [(m["x0"], m["y0"]), (m["x1"], m["y0"]), (m["x1"], m["y1"]), (m["x0"], m["y1"])]))
    out.append(("text", "A-TEXT", ((28.0, 19.5), "MEZZANINE +3.20 (OFFICES)", 0.3)))
    st = m["stairs"]
    k = int(round(m["deck"] / 0.178))
    for i in range(k + 1):
        x = st["x0"] + i * 0.25
        out.append(("line", "A-MARK", ((x, st["y"]), (x, st["y"] + st["width"]))))
    out.append(("line", "A-MARK", ((st["x0"], st["y"] + 0.5), (st["x0"] + k * 0.25, st["y"] + 0.5))))
    for name, x, y, w_, h_ in L.MACHINES:
        out.append(("poly", "E-MACH", [(x - w_ / 2, y - h_ / 2), (x + w_ / 2, y - h_ / 2), (x + w_ / 2, y + h_ / 2),
                                       (x - w_ / 2, y + h_ / 2)]))
        out.append(("text", "A-TEXT", ((x - w_ / 2 + 0.15, y - 0.12), name, 0.25)))
    for line in L.WALKWAYS:
        for (ax, ay), (bx, by) in zip(line[:-1], line[1:]):
            out.append(("line", "A-MARK", ((ax, ay), (bx, by))))
    for name, r in L.ROOMS.items():
        x0, x1, y0, y1 = W.room_rect(plan, plan.rooms[name])
        out.append(("text", "A-TEXT", (((x0 + x1) / 2 - 3.0, (y0 + y1) / 2 + 3.2), r["label"], 0.6)))
        out.append(("text", "A-TEXT", (((x0 + x1) / 2 - 3.0, (y0 + y1) / 2 + 2.5),
                                       f"{(x1 - x0):.1f} x {(y1 - y0):.1f} m  EAVES +{r['eaves']:.2f}", 0.3)))
    # overall dimensions (lines + text)
    for (p0, p1, off, lab) in (((-0.15, -0.15), (40.15, -0.15), -5.0, "40 300"),
                               ((-0.15, -0.15), (-0.15, 22.15), -5.0, "22 300"),
                               ((-0.15, -0.15), (26.0, -0.15), -6.2, "26 150"),
                               ((26.0, -0.15), (40.15, -0.15), -6.2, "14 150")):
        horiz = abs(p1[1] - p0[1]) < 1e-6
        if horiz:
            a, b = (p0[0], p0[1] + off), (p1[0], p1[1] + off)
            out.append(("line", "A-DIMS", (a, b)))
            for x in (p0[0], p1[0]):
                out.append(("line", "A-DIMS", ((x, a[1] - 0.3), (x, a[1] + 0.3))))
                out.append(("line", "A-DIMS", ((x - 0.2, a[1] - 0.2), (x + 0.2, a[1] + 0.2))))
            out.append(("text", "A-DIMS", (((a[0] + b[0]) / 2 - 0.9, a[1] + 0.2), lab, 0.35)))
        else:
            a, b = (p0[0] + off, p0[1]), (p1[0] + off, p1[1])
            out.append(("line", "A-DIMS", (a, b)))
            for y in (p0[1], p1[1]):
                out.append(("line", "A-DIMS", ((a[0] - 0.3, y), (a[0] + 0.3, y))))
                out.append(("line", "A-DIMS", ((a[0] - 0.2, y - 0.2), (a[0] + 0.2, y + 0.2))))
            out.append(("text", "A-DIMS", ((a[0] - 0.4, (a[1] + b[1]) / 2 - 0.9), lab, 0.35, 90.0)))
    out.append(("text", "A-TEXT", ((0.0, -8.5), "INVENTED WORKSHOP - STUDY 0571 - GROUND FLOOR - 1:125 - NOT A REAL "
                                                "BUILDING", 0.45)))
    return out


def write_dxf(prims, path):
    wr = dxf.Writer({k: v for k, v in LAYERS.items()})
    for kind, layer, dat in prims:
        if kind == "poly":
            wr.polyline([(x * MM, y * MM) for x, y in dat], closed=True, layer=layer)
        elif kind == "line":
            (ax, ay), (bx, by) = dat
            wr.line((ax * MM, ay * MM), (bx * MM, by * MM), layer=layer)
        elif kind == "arc":
            (cx, cy), r, a0, a1 = dat
            wr.arc((cx * MM, cy * MM), r * MM, a0, a1, layer=layer)
        elif kind == "circle":
            (cx, cy), r = dat
            wr.circle((cx * MM, cy * MM), r * MM, layer=layer)
        elif kind == "text":
            (x, y), s, h = dat[:3]
            ang = dat[3] if len(dat) > 3 else 0.0
            wr.text((x * MM, y * MM), s, h * MM, layer=layer, angle=ang)
    return wr.write(path)


# PDF: A3 landscape, 1:125, the plan's origin at (55 mm, 75 mm) of the page
PAGE = pdf.A3
SCALE = 1000.0 / 125.0          # mm on paper per metre
ORIGIN = (55.0, 75.0)


def to_paper(x, y):
    return ORIGIN[0] + x * SCALE, ORIGIN[1] + y * SCALE


def write_pdf(prims, path):
    doc = pdf.Document(title="Invented workshop - study 0571")
    pg = doc.page(PAGE)
    style = {"A-WALL": dict(width=0.35), "A-DOOR": dict(width=0.18), "A-GLAZ": dict(width=0.13, stroke=(0, 0.3, 0.6)),
             "S-COLS": dict(width=0.25, fill=(0.2, 0.2, 0.2)), "S-GRID": dict(width=0.1, stroke=(0.5, 0.5, 0.5),
                                                                            dash=(4, 1, 1, 1)),
             "A-DIMS": dict(width=0.12), "A-CRANE": dict(width=0.2, dash=(3, 2), stroke=(0.5, 0, 0.5)),
             "E-MACH": dict(width=0.15, stroke=(0, 0, 0.6)), "A-MARK": dict(width=0.12, stroke=(0.6, 0.4, 0))}
    for kind, layer, dat in prims:
        st = style.get(layer, {})
        if kind == "poly":
            fill = (0.55, 0.55, 0.55) if layer == "A-WALL" else st.get("fill")
            pg.path([to_paper(*p) for p in dat], closed=True, fill=fill,
                    **{k: v for k, v in st.items() if k != "fill"})
        elif kind == "line":
            pg.line(to_paper(*dat[0]), to_paper(*dat[1]), **{k: v for k, v in st.items() if k != "fill"})
        elif kind == "arc":
            (cx, cy), r, a0, a1 = dat
            pg.arc(to_paper(cx, cy), r * SCALE, a0, a1, width=0.12, dash=(1.5, 1))
        elif kind == "circle":
            pg.circle(to_paper(*dat[0]), dat[1] * SCALE, width=0.1)
        elif kind == "text":
            (x, y), s, h = dat[:3]
            px, py = to_paper(x, y)
            ang = dat[3] if len(dat) > 3 else 0.0
            if ang:
                continue                     # (the page writer has no turned text; the DXF keeps it)
            pg.text(px, py, s, size=max(4.0, h * SCALE * 1.6))
    pg.rect(10, 10, PAGE[0] - 20, PAGE[1] - 20, width=0.5)
    return doc.write(path)


def scan(png_in, png_out, seed=4):
    """A phone photo of the printed plan: grey paper, turned 1.3°, slightly blurred, a little noise."""
    import pypdfium2  # noqa: F401  (only to say it is the same environment)
    from PIL import Image, ImageFilter
    im = Image.open(png_in).convert("L")
    im = im.rotate(1.3, resample=Image.BICUBIC, expand=True, fillcolor=255)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    a = np.asarray(im, np.float32)
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    shade = 0.88 + 0.08 * (xx / a.shape[1]) - 0.05 * (yy / a.shape[0])          # uneven light
    a = a * shade + rng.normal(0, 4.0, a.shape)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(png_out, optimize=True)
    return Image.open(png_out).size


def main(out):
    os.makedirs(out, exist_ok=True)
    plan = W.from_layout(L)
    prims = drawing(plan)
    write_dxf(prims, os.path.join(out, "workshop_plan.dxf"))
    write_pdf(prims, os.path.join(out, "workshop_plan.pdf"))
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(os.path.join(out, "workshop_plan.pdf"))
    page = doc[0]
    dpi = 150
    bm = page.render(scale=dpi / 72.0)
    img = bm.to_pil()
    img.save(os.path.join(out, "workshop_plan_150dpi.png"))
    size = scan(os.path.join(out, "workshop_plan_150dpi.png"), os.path.join(out, "workshop_plan_photo.png"))
    # where the plan's two dimension-line ends lie on the clean picture (truth for the two-click scale)
    px = dpi / 25.4
    H = PAGE[1]

    def pix(x, y):
        X, Y = to_paper(x, y)
        return X * px, (H - Y) * px
    truth = {"dpi": dpi, "page_mm": PAGE, "a": pix(-0.15, -0.15 - 5.0), "b": pix(40.15, -0.15 - 5.0),
             "distance_m": 40.3, "photo_size": size, "turn_deg": 1.3}
    with open(os.path.join(out, "plan_truth.json"), "w") as f:
        json.dump(truth, f, indent=1)
    print({k: os.path.getsize(os.path.join(out, k)) for k in os.listdir(out)})


if __name__ == "__main__":
    main(sys.argv[1])
