"""The floor plan under the workshop (task 0619, study 0571 §2.1) – no Blender.

A plan is a picture (a photo or a scan), a page of a PDF or a DXF drawing. It lies on the floor as a picture; a PDF's
and a DXF's lines are kept too, for snapping a click to a line's end.

**Coordinates.** Each plan has its own *native* units: a picture's pixels (x right, y **up**, (0, 0) the picture's
lower left corner – the way Blender keeps pixels), or a DXF's metres. ``Placement`` puts native points on the floor
(metres, the scene's x / y): turned by ``turn`` about the native origin, scaled by ``unit_m`` (metres per native unit),
moved by ``(x, y)``. The Blender side gives the plan object exactly that transform.

* ``two_clicks`` – the scale (and the turn) from two points clicked on the plan as it lies now + the distance typed
  between them; the first point stays where it is. A plan photographed a little skewed is turned straight when the
  clicked line runs within ``STRAIGHTEN_DEG`` of the floor's x or y axis.
* ``snap`` – the nearest line end / middle / point on a line of the plan's own lines within a radius.
* ``pdf_*`` – a PDF page drawn to a picture (150 dpi) and its line art in that picture's pixels (pypdfium2; without the
  wheel ``have_pdf()`` is False and ``PDF_MISSING`` says so in a sentence).
* ``draw_lines`` – a DXF's lines drawn as a picture (dark lines on light paper), ``dxf_frame`` = where it lies.
* ``offers`` – a photo above ``BIG_BYTES`` gets the offer "Make it smaller (4096 px)" (owner's pick photo=keep: the
  picture is kept as it came unless the user takes the offer).
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass

PICTURE_EXT = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp")
KINDS = ("PICTURE", "PDF", "DXF")
KIND_WORDS = {"PICTURE": "picture", "PDF": "PDF page", "DXF": "DXF drawing"}
DPI = 150                                     # a PDF page is drawn at this many dots per inch (study 0571)
MOST_PDF_PX = 8192                            # … but never wider / taller than this
BIG_BYTES = 5 * 1024 * 1024                   # a photo larger than this gets the offer to make it smaller
SMALLER_PX = 4096                             # … to this many pixels on its long side
DXF_PX = 4096                                 # a DXF's picture: this many pixels on its long side at most …
DXF_PX_PER_M = 100.0                          # … and at most this many per metre (1 cm a pixel)
DXF_MARGIN = 0.03                             # of the drawing's size, round its picture
FIRST_LONG_SIDE = 40.0                        # m: a picture without a scale yet lies this long on the floor
STRAIGHTEN_DEG = 10.0                         # a clicked line within this of an axis is turned onto it
LIFT = 0.002                                  # m: the plan lies this far above the floor
MOST_LINES = 200_000                          # lines kept of one plan for snapping

PDF_MISSING = ("PDF pages cannot be read on this PC: the PDF part of the app (pypdfium2) is missing. Load the plan as "
               "a picture or a DXF instead, or install the app again.")
UNKNOWN_FILE = "This kind of file cannot be a plan: load a picture (PNG, JPG …), a PDF or a DXF"


class PlanError(ValueError):
    """A plain sentence for the user."""


def kind_of(path: str) -> str:
    """'PICTURE', 'PDF' or 'DXF' from the file's ending; ``PlanError`` with a sentence for anything else."""
    ext = os.path.splitext(path)[1].lower()
    if ext in PICTURE_EXT:
        return "PICTURE"
    if ext == ".pdf":
        return "PDF"
    if ext == ".dxf":
        return "DXF"
    if ext == ".dwg":
        from .dxf_read import DWG
        raise PlanError(DWG)
    raise PlanError(UNKNOWN_FILE)


# ---------------------------------------------------------------------------------------------------- placement

@dataclass
class Placement:
    unit_m: float = 1.0          # metres per native unit (a pixel, or a DXF metre)
    turn: float = 0.0            # radians, anticlockwise seen from above
    x: float = 0.0               # metres: where the native origin lies on the floor
    y: float = 0.0

    def to_floor(self, u: float, v: float) -> tuple:
        c, s = math.cos(self.turn), math.sin(self.turn)
        return (self.x + self.unit_m * (c * u - s * v), self.y + self.unit_m * (s * u + c * v))

    def from_floor(self, X: float, Y: float) -> tuple:
        c, s = math.cos(self.turn), math.sin(self.turn)
        dx, dy = (X - self.x) / self.unit_m, (Y - self.y) / self.unit_m
        return (c * dx + s * dy, -s * dx + c * dy)

    def corners(self, w: float, h: float, u0: float = 0.0, v0: float = 0.0) -> list:
        """The floor corners of the native rectangle (u0, v0) – (u0 + w, v0 + h), anticlockwise from lower left."""
        return [self.to_floor(u, v) for u, v in ((u0, v0), (u0 + w, v0), (u0 + w, v0 + h), (u0, v0 + h))]


def first_placement(w: float, h: float, unit_m: float | None, centre=(0.0, 0.0)) -> Placement:
    """Where a new plan lies first: a DXF at its own scale (``unit_m`` 1), a picture ``FIRST_LONG_SIDE`` long; its
    middle on ``centre`` (the model's)."""
    um = unit_m if unit_m else FIRST_LONG_SIDE / max(w, h, 1e-9)
    return Placement(um, 0.0, centre[0] - um * w / 2, centre[1] - um * h / 2)


def centred(p: Placement, w: float, h: float, centre, u0: float = 0.0, v0: float = 0.0) -> Placement:
    """``p`` moved so the middle of the native rectangle lies on ``centre``."""
    mx, my = p.to_floor(u0 + w / 2, v0 + h / 2)
    return Placement(p.unit_m, p.turn, p.x + centre[0] - mx, p.y + centre[1] - my)


@dataclass
class ScaleResult:
    place: Placement
    clicked_m: float            # the distance between the two clicks as the plan lay before
    factor: float               # new size / old size
    turned_deg: float           # the turn added to straighten it (0 when not straightened)


def two_clicks(p: Placement, a_floor, b_floor, metres: float, straighten: bool = True) -> ScaleResult:
    """Scale (and straighten) the plan so the two clicked points lie ``metres`` apart; the first stays put."""
    if not (metres > 0 and math.isfinite(metres)):
        raise PlanError("Type the distance between the two points (more than 0)")
    a = p.from_floor(*a_floor)
    b = p.from_floor(*b_floor)
    du, dv = b[0] - a[0], b[1] - a[1]
    native = math.hypot(du, dv)
    clicked = native * p.unit_m
    if clicked < 1e-6 or native < 1e-12:
        raise PlanError("The two points lie on top of each other: click two points far apart")
    unit_m = metres / native
    turn = p.turn
    turned = 0.0
    if straighten:
        on_floor = turn + math.atan2(dv, du)                       # the clicked line's direction on the floor
        quarter = math.pi / 2
        target = round(on_floor / quarter) * quarter
        off = on_floor - target
        if abs(off) <= math.radians(STRAIGHTEN_DEG) and abs(off) > 1e-9:
            turn -= off
            turned = -math.degrees(off)
    q = Placement(unit_m, turn, 0.0, 0.0)
    ax, ay = q.to_floor(*a)
    return ScaleResult(Placement(unit_m, turn, a_floor[0] - ax, a_floor[1] - ay), clicked, unit_m / p.unit_m, turned)


def turned_about(p: Placement, angle: float, centre) -> Placement:
    """``p`` turned by ``angle`` (radians) about the floor point ``centre``."""
    c, s = math.cos(angle), math.sin(angle)
    dx, dy = p.x - centre[0], p.y - centre[1]
    return Placement(p.unit_m, p.turn + angle, centre[0] + c * dx - s * dy, centre[1] + s * dx + c * dy)


def norm_deg(deg: float) -> float:
    """An angle in degrees as −180 … 180."""
    d = math.fmod(deg + 180.0, 360.0)
    return (d + 360.0 if d < 0 else d) - 180.0


# ---------------------------------------------------------------------------------------------------- snapping

def snap(lines, p, radius: float):
    """(kind, (u, v)) – the nearest snap point to ``p`` among ``lines`` [(x0, y0, x1, y1), …] (native units) within
    ``radius``: a line's end first, then its middle, then the nearest point on a line; ('none', p) when nothing is that
    near."""
    import numpy as np
    if lines is None or len(lines) == 0:
        return "none", (float(p[0]), float(p[1]))
    S = np.asarray(lines, dtype=float).reshape(-1, 4)
    px, py = float(p[0]), float(p[1])
    # only lines whose box comes within the radius (a big plan has 10 000s)
    near = ((np.minimum(S[:, 0], S[:, 2]) - radius <= px) & (np.maximum(S[:, 0], S[:, 2]) + radius >= px)
            & (np.minimum(S[:, 1], S[:, 3]) - radius <= py) & (np.maximum(S[:, 1], S[:, 3]) + radius >= py))
    S = S[near]
    if len(S) == 0:
        return "none", (px, py)
    for kind, pts in (("end", np.vstack([S[:, 0:2], S[:, 2:4]])), ("middle", (S[:, 0:2] + S[:, 2:4]) / 2)):
        dd = np.hypot(pts[:, 0] - px, pts[:, 1] - py)
        k = int(np.argmin(dd))
        if dd[k] <= radius:
            return kind, (float(pts[k, 0]), float(pts[k, 1]))
    d = S[:, 2:4] - S[:, 0:2]
    L2 = (d * d).sum(1)
    t = np.where(L2 > 0, ((px - S[:, 0]) * d[:, 0] + (py - S[:, 1]) * d[:, 1]) / np.where(L2 > 0, L2, 1), 0)
    t = np.clip(t, 0, 1)
    q = S[:, 0:2] + d * t[:, None]
    dd = np.hypot(q[:, 0] - px, q[:, 1] - py)
    k = int(np.argmin(dd))
    if dd[k] <= radius:
        return "on line", (float(q[k, 0]), float(q[k, 1]))
    return "none", (px, py)


# ---------------------------------------------------------------------------------------------------- DXF picture

@dataclass
class Frame:
    """Where a DXF's picture lies in the drawing's metres: lower left (u0, v0), size w × h, its pixels."""
    u0: float
    v0: float
    w: float
    h: float
    px_w: int
    px_h: int

    @property
    def px_per_m(self) -> float:
        return self.px_w / self.w


def dxf_frame(bounds) -> Frame:
    """The picture's frame round a drawing's bounds (x0, y0, x1, y1) in metres."""
    x0, y0, x1, y1 = bounds
    w, h = max(x1 - x0, 1e-3), max(y1 - y0, 1e-3)
    m = DXF_MARGIN * max(w, h)
    w, h = w + 2 * m, h + 2 * m
    ppm = min(DXF_PX_PER_M, DXF_PX / max(w, h))
    pw, ph = max(16, int(math.ceil(w * ppm))), max(16, int(math.ceil(h * ppm)))
    return Frame(x0 - m, y0 - m, pw / ppm, ph / ppm, pw, ph)


def line_px(frame: Frame) -> int:
    """How wide a DXF's lines are drawn, in pixels: 1/800 of the picture's long side (5 px on 4096), at least 2 – so
    the walls still show when the whole plan is in view (2 px vanished there: task 0619's first pictures)."""
    return max(2, int(round(max(frame.px_w, frame.px_h) / 800.0)))


def draw_lines(segments, frame: Frame, colours: dict | None = None, width: int | None = None):
    """The segments [(layer, x0, y0, x1, y1), …] (metres) drawn into an RGBA float picture (rows bottom up, as Blender
    keeps them): light paper, dark lines ``width`` px wide (``line_px``); ``colours`` = {layer: (r, g, b)} (else dark
    grey). Where lines of two colours lie on each other (a door on a wall), the layer drawn later shows."""
    import numpy as np
    W, H = frame.px_w, frame.px_h
    img = np.empty((H, W, 4), np.float32)
    img[..., :3] = (0.96, 0.955, 0.94)
    img[..., 3] = 1.0
    if not segments:
        return img
    ppm = frame.px_per_m
    by_colour: dict = {}
    for s in segments:
        c = (colours or {}).get(s[0], (0.13, 0.13, 0.15))
        by_colour.setdefault(tuple(c), []).append(s[1:5])
    pal = list(by_colour)
    ink = np.zeros((H, W), np.uint8 if len(pal) < 255 else np.uint16)       # 0 = paper, k = colour pal[k - 1]
    for k, col in enumerate(pal, 1):
        S = np.asarray(by_colour[col], np.float64)
        x0 = (S[:, 0] - frame.u0) * ppm
        y0 = (S[:, 1] - frame.v0) * ppm
        x1 = (S[:, 2] - frame.u0) * ppm
        y1 = (S[:, 3] - frame.v0) * ppm
        n = np.maximum(1, np.ceil(np.hypot(x1 - x0, y1 - y0) * 1.5)).astype(np.int64)
        n = np.minimum(n, 4 * (W + H))
        idx = np.repeat(np.arange(len(S)), n + 1)
        start = np.repeat(np.cumsum(n + 1) - (n + 1), n + 1)
        t = (np.arange(idx.size) - start) / np.repeat(n, n + 1)
        xi = np.floor(x0[idx] + (x1[idx] - x0[idx]) * t).astype(np.int64)
        yi = np.floor(y0[idx] + (y1[idx] - y0[idx]) * t).astype(np.int64)
        ok = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
        ink[yi[ok], xi[ok]] = k
    w = line_px(frame) if width is None else max(1, int(width))
    lo, hi = (w - 1) // 2, w // 2                     # a square pen w px wide round each drawn pixel
    for axis in (1, 0):
        grown = ink.copy()
        for d in list(range(1, lo + 1)) + list(range(-hi, 0)):
            sh = np.zeros_like(ink)
            if axis == 1:
                if d > 0:
                    sh[:, d:] = ink[:, :-d]
                else:
                    sh[:, :d] = ink[:, -d:]
            elif d > 0:
                sh[d:, :] = ink[:-d, :]
            else:
                sh[:d, :] = ink[-d:, :]
            take = (grown == 0) & (sh != 0)
            grown[take] = sh[take]
        ink = grown
    cols = np.asarray([(0.0, 0.0, 0.0)] + [tuple(c) for c in pal], np.float32)
    on = ink != 0
    img[on, :3] = cols[ink[on]]
    return img


ACI_RGB = {1: (0.75, 0.1, 0.1), 2: (0.6, 0.5, 0.0), 3: (0.1, 0.5, 0.1), 4: (0.0, 0.45, 0.55), 5: (0.1, 0.2, 0.7),
           6: (0.55, 0.1, 0.55), 8: (0.45, 0.45, 0.45), 9: (0.6, 0.6, 0.6)}


def layer_colours(layer_info) -> dict:
    """{layer: rgb} – the drawing's own layer colours darkened for light paper (white / black / unknown: dark grey)."""
    return {name: ACI_RGB.get(getattr(ly, "colour", 7), (0.13, 0.13, 0.15)) for name, ly in layer_info.items()}


def native_lines(segments, frame: Frame | None = None) -> list:
    """A DXF's segments as plain (x0, y0, x1, y1) in metres (the DXF plan's native units), at most ``MOST_LINES``."""
    return [tuple(s[1:5]) for s in segments[:MOST_LINES]]


# ---------------------------------------------------------------------------------------------------- PDF

_HAVE_PDF: list = []                          # the answer of have_pdf, asked once (a blocked DLL is not retried
                                              # at every redraw – task 0619's review)


def have_pdf() -> bool:
    if not _HAVE_PDF:
        try:
            import pypdfium2  # noqa: F401
            _HAVE_PDF.append(True)
        except Exception:  # noqa: BLE001 - a missing or broken wheel: no PDF, the rest works
            _HAVE_PDF.append(False)
    return _HAVE_PDF[0]


def _pdf(path: str):
    """The PDF as a pypdfium2 document. The file is read into memory first, so PDFium never holds it open (a PDF the
    user wants to delete or save again stays free on Windows, also when PDFium refuses it – task 0619's review)."""
    if not have_pdf():
        raise PlanError(PDF_MISSING)
    import pypdfium2 as pdfium
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError as exc:
        raise PlanError(f"The file could not be opened: {exc.strerror or exc}") from None
    try:
        doc = pdfium.PdfDocument(data)
    except pdfium.PdfiumError as exc:
        text = str(exc).lower()
        if "password" in text:
            raise PlanError("This PDF is locked with a password: save it again without one, or load a picture of "
                            "the plan") from None
        raise PlanError(f"This PDF could not be read ({exc}). Save it again, or load a picture of the plan") from None
    if len(doc) < 1:
        doc.close()
        raise PlanError("This PDF has no pages. Save it again, or load a picture of the plan")
    return doc


def pdf_pages(path: str) -> int:
    doc = _pdf(path)
    try:
        return len(doc)
    finally:
        doc.close()


def _dpi_for(page, dpi: float) -> float:
    w, h = page.get_size()                                       # points
    longest = max(w, h) / 72.0 * dpi
    return dpi if longest <= MOST_PDF_PX else dpi * MOST_PDF_PX / longest


def pdf_page(path: str, page_no: int, dpi: float = DPI, lines: bool = True):
    """Page ``page_no`` (0 = the first) drawn at ``dpi``: (pixels, lines) – pixels an RGBA uint8 array with rows
    **bottom up** (Blender's order), lines [(x0, y0, x1, y1)] in those pixels (y up) – the page's drawn lines, for
    snapping (``MOST_LINES`` at most)."""
    import numpy as np
    doc = _pdf(path)
    try:
        n = len(doc)
        if not 0 <= page_no < n:
            raise PlanError(f"The PDF has {n} page{'s' if n != 1 else ''}: pick one of them")
        page = doc[page_no]
        d = _dpi_for(page, dpi)
        bm = page.render(scale=d / 72.0, fill_color=(255, 255, 255, 255), rev_byteorder=True)
        arr = bm.to_numpy()                                      # rows top down, RGB(A) or BGR(A)
        H, W = arr.shape[0], arr.shape[1]
        if arr.ndim == 2:
            rgba = np.empty((H, W, 4), np.uint8)
            rgba[..., :3] = arr[..., None]
        else:
            rgba = np.empty((H, W, 4), np.uint8)
            rgba[..., :3] = arr[..., :3]
        rgba[..., 3] = 255
        rgba = np.ascontiguousarray(rgba[::-1])
        segs = _pdf_lines(page, bm, H) if lines else []
        return rgba, segs
    finally:
        doc.close()


def _pdf_lines(page, bm, H: int) -> list:
    import pypdfium2.raw as R
    import ctypes
    conv = bm.get_posconv(page)
    # page points -> bitmap pixels is affine: read it from three points far apart (the converter rounds to pixels)
    far = 100_000.0
    o = conv.to_bitmap(0.0, 0.0)
    ex = conv.to_bitmap(far, 0.0)
    ey = conv.to_bitmap(0.0, far)
    A = ((ex[0] - o[0]) / far, (ey[0] - o[0]) / far, (ex[1] - o[1]) / far, (ey[1] - o[1]) / far, o[0], o[1])

    def dev(x, y):                                               # page point -> picture pixel, y up
        return A[0] * x + A[1] * y + A[4], H - (A[2] * x + A[3] * y + A[5])

    out: list = []

    def mul(m, k):                                               # (a b c d e f) as PDF: x' = a x + c y + e
        return (k[0] * m[0] + k[1] * m[2], k[0] * m[1] + k[1] * m[3], k[2] * m[0] + k[3] * m[2],
                k[2] * m[1] + k[3] * m[3], k[4] * m[0] + k[5] * m[2] + m[4], k[4] * m[1] + k[5] * m[3] + m[5])

    def matrix(obj):
        fm = R.FS_MATRIX()
        if R.FPDFPageObj_GetMatrix(obj, ctypes.byref(fm)):
            return (fm.a, fm.b, fm.c, fm.d, fm.e, fm.f)
        return (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)

    def path(obj, m):
        n = R.FPDFPath_CountSegments(obj)
        x, y = ctypes.c_float(), ctypes.c_float()
        start = cur = None
        bez: list = []
        for i in range(n):
            if len(out) >= MOST_LINES:
                return
            seg = R.FPDFPath_GetPathSegment(obj, i)
            if not seg or not R.FPDFPathSegment_GetPoint(seg, ctypes.byref(x), ctypes.byref(y)):
                continue
            px = (m[0] * x.value + m[2] * y.value + m[4], m[1] * x.value + m[3] * y.value + m[5])
            t = R.FPDFPathSegment_GetType(seg)
            if t == R.FPDF_SEGMENT_MOVETO:
                start = cur = px
                bez = []
            elif t == R.FPDF_SEGMENT_LINETO and cur is not None:
                out.append((*dev(*cur), *dev(*px)))
                cur = px
            elif t == R.FPDF_SEGMENT_BEZIERTO and cur is not None:
                bez.append(px)
                if len(bez) == 3:
                    p0, (p1, p2, p3) = cur, bez
                    prev = p0
                    for k in range(1, 9):
                        s = k / 8
                        q = tuple((1 - s) ** 3 * p0[j] + 3 * (1 - s) ** 2 * s * p1[j] + 3 * (1 - s) * s * s * p2[j]
                                  + s ** 3 * p3[j] for j in (0, 1))
                        out.append((*dev(*prev), *dev(*q)))
                        prev = q
                    cur, bez = p3, []
            if R.FPDFPathSegment_GetClose(seg) and cur is not None and start is not None and cur != start:
                out.append((*dev(*cur), *dev(*start)))
                cur = start

    def walk(get, count, m, depth):
        for i in range(count):
            obj = get(i)
            if not obj:
                continue
            kind = R.FPDFPageObj_GetType(obj)
            mm = mul(m, matrix(obj))
            if kind == R.FPDF_PAGEOBJ_PATH:
                path(obj, mm)
            elif kind == R.FPDF_PAGEOBJ_FORM and depth < 8:
                walk(lambda k, o=obj: R.FPDFFormObj_GetObject(o, k), R.FPDFFormObj_CountObjects(obj), mm, depth + 1)
            if len(out) >= MOST_LINES:
                return

    raw = page.raw
    walk(lambda k: R.FPDFPage_GetObject(raw, k), R.FPDFPage_CountObjects(raw), (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), 0)
    return out


# ---------------------------------------------------------------------------------------------------- pictures

def offers(size_bytes: int, w: int, h: int) -> list:
    """What the Load step offers for a picture: [('SMALLER', text)] when it is big (> 5 MB), else []."""
    if size_bytes > BIG_BYTES and max(w, h) > SMALLER_PX:
        mb = size_bytes / (1024 * 1024)
        nw, nh = smaller_size(w, h)
        return [("SMALLER", f"The picture is {mb:.1f} MB ({w} × {h} px) and goes into the project as it is. "
                            f"Make it smaller ({nw} × {nh} px) to keep the project lighter")]
    return []


def smaller_size(w: int, h: int, longest: int = SMALLER_PX) -> tuple:
    if max(w, h) <= longest:
        return w, h
    f = longest / max(w, h)
    return max(1, round(w * f)), max(1, round(h * f))
