"""A small own PDF writer (task 0412, Lifting L7): vector pages – lines, polygons, circles, text – and RGB pictures, in
plain Python (``zlib`` only), no Blender and no new library.

* Sizes in **mm**, the origin at the page's **bottom left** (PDF's own way round); colours as (r, g, b) 0 … 1.
* Text in the PDF's built-in fonts Helvetica and Helvetica-Bold (every PDF reader has them, nothing is embedded),
  WinAnsi encoding: ä, é, °, ×, – and the other Western letters print as they are, anything else as "?".
  ``text_width`` measures with the fonts' own widths (Adobe's metrics), so tables wrap their words right.
* Pictures: 8-bit RGB rows, top row first, stored compressed (FlateDecode).

``Document`` collects pages (``page``) and writes the file (``to_bytes`` / ``write``); ``Page`` is one page's drawing.
"""

from __future__ import annotations

import math
import zlib

MM = 72.0 / 25.4                      # PDF points per mm
A4 = (297.0, 210.0)                   # landscape, mm
A3 = (420.0, 297.0)
PAPERS = {"A4": A4, "A3": A3}

# Adobe's Helvetica / Helvetica-Bold widths (1/1000 em) of the characters 32 … 126
_W = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556,
      556, 556, 556, 556, 278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556,
      833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500,
      556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500,
      334, 260, 334, 584]
_WB = [278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556,
       556, 556, 556, 556, 333, 333, 584, 584, 584, 611, 975, 722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611,
       833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 333, 278, 333, 584, 556, 333, 556, 611, 556,
       611, 556, 333, 611, 611, 278, 278, 556, 278, 889, 611, 611, 611, 611, 389, 556, 333, 611, 556, 778, 556, 556, 500,
       389, 280, 389, 584]
_OTHER = {"–": 556, "—": 1000, "×": 584, "°": 400, "·": 278, "²": 333, "³": 333, "µ": 556, "±": 584, "…": 1000,
          "’": 222, "‘": 222, "“": 333, "”": 333, "€": 556}

FONTS = {"regular": "F1", "bold": "F2"}


_OTHER_BOLD = {"µ": 611, "’": 278, "‘": 278, "“": 500, "”": 500}


# task 0705: characters WinAnsi lacks that a text in the user's units holds – feet + inches marks (5′ 3 5/16″) and the
# minus sign – written as the nearest it has (they printed as "?")
_PLAIN = str.maketrans({"′": "'", "″": '"', "−": "-"})


def _char_w(ch: str, bold: bool) -> int:
    ch = ch.translate(_PLAIN)
    o = ord(ch)
    if 32 <= o <= 126:
        return (_WB if bold else _W)[o - 32]
    try:
        ch.encode("cp1252")
    except UnicodeEncodeError:
        return _char_w("?", bold)                   # printed as "?"
    if bold and ch in _OTHER_BOLD:
        return _OTHER_BOLD[ch]
    return _OTHER.get(ch, 556)


def text_width(s: str, size: float, bold: bool = False) -> float:
    """The width of ``s`` in mm at ``size`` points."""
    return sum(_char_w(c, bold) for c in s) / 1000.0 * size / MM


def wrap(s: str, width: float, size: float, bold: bool = False) -> list[str]:
    """``s`` in lines no wider than ``width`` mm (a word longer than that stands alone on its line)."""
    out = []
    for para in str(s).split("\n"):
        line = ""
        for word in para.split(" "):
            cand = word if not line else line + " " + word
            if line and text_width(cand, size, bold) > width:
                out.append(line)
                line = word
            else:
                line = cand
        out.append(line)
    return out


def encode(s: str) -> bytes:
    """``s`` as a PDF string literal's bytes (WinAnsi; what it cannot hold becomes "?")."""
    b = str(s).translate(_PLAIN).encode("cp1252", errors="replace")
    return b.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)").replace(b"\r", b" ").replace(b"\n", b" ")


def text_string(s: str) -> bytes:
    """``s`` as a PDF text string for the document info (title, author …): UTF-16BE with a byte-order mark, so a
    dash or an accent shows as written (cp1252 bytes are read as PDFDocEncoding there: an en dash came out as "Œ")."""
    s = str(s).replace("\r", " ").replace("\n", " ")
    return b"<" + (b"\xfe\xff" + s.encode("utf-16-be", errors="replace")).hex().upper().encode("ascii") + b">"


def _n(x: float) -> str:
    """A number for the content stream: short, never '-0' or an exponent."""
    v = float(x)
    if not math.isfinite(v):
        return "0"
    v = round(v, 3)
    if v == 0:
        return "0"
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return s


def _rgb(c) -> tuple:
    return tuple(min(1.0, max(0.0, float(x))) for x in c[:3])


class Page:
    """One page: drawing calls in mm (origin bottom left)."""

    def __init__(self, w: float, h: float):
        self.w, self.h = float(w), float(h)
        self.ops: list[str] = []
        self.images: set = set()

    # -- state ------------------------------------------------------------------------------------------------------
    def _style(self, stroke=None, fill=None, width: float | None = None, dash=None):
        if stroke is not None:
            self.ops.append("%s %s %s RG" % tuple(_n(x) for x in _rgb(stroke)))
        if fill is not None:
            self.ops.append("%s %s %s rg" % tuple(_n(x) for x in _rgb(fill)))
        if width is not None:
            self.ops.append(f"{_n(width * MM)} w")
        if dash:
            self.ops.append("[" + " ".join(_n(d * MM) for d in dash) + "] 0 d")
        else:
            self.ops.append("[] 0 d")

    # -- shapes -----------------------------------------------------------------------------------------------------
    def path(self, pts, closed: bool = False, stroke=(0, 0, 0), fill=None, width: float = 0.25, dash=None) -> None:
        """A line through ``pts`` [(x, y) mm]; ``closed`` joins the last to the first; ``fill`` an RGB fills it,
        ``stroke`` None draws no outline."""
        pts = [(float(x), float(y)) for x, y in pts]
        if len(pts) < 2 or (stroke is None and fill is None):
            return
        self.ops.append("q")
        self._style(stroke, fill, width, dash)
        self.ops.append("1 j 1 J")
        self.ops.append(f"{_n(pts[0][0] * MM)} {_n(pts[0][1] * MM)} m")
        self.ops += [f"{_n(x * MM)} {_n(y * MM)} l" for x, y in pts[1:]]
        if closed:
            self.ops.append("h")
        op = "B" if (fill is not None and stroke is not None) else ("f" if fill is not None else "S")
        self.ops.append(op)
        self.ops.append("Q")

    def line(self, a, b, **kw) -> None:
        self.path([a, b], **kw)

    def rect(self, x, y, w, h, **kw) -> None:
        self.path([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], closed=True, **kw)

    def circle(self, c, r: float, n: int = 0, **kw) -> None:
        """A circle (4 Bézier quarters) of radius ``r`` mm round ``c``."""
        k = 0.5522847498 * r
        x, y = float(c[0]), float(c[1])
        stroke, fill = kw.get("stroke", (0, 0, 0)), kw.get("fill")
        if stroke is None and fill is None:
            return
        self.ops.append("q")
        self._style(stroke, fill, kw.get("width", 0.25), kw.get("dash"))
        p = lambda a, b: f"{_n(a * MM)} {_n(b * MM)}"  # noqa: E731
        self.ops.append(f"{p(x + r, y)} m")
        self.ops.append(f"{p(x + r, y + k)} {p(x + k, y + r)} {p(x, y + r)} c")
        self.ops.append(f"{p(x - k, y + r)} {p(x - r, y + k)} {p(x - r, y)} c")
        self.ops.append(f"{p(x - r, y - k)} {p(x - k, y - r)} {p(x, y - r)} c")
        self.ops.append(f"{p(x + k, y - r)} {p(x + r, y - k)} {p(x + r, y)} c")
        self.ops.append("h " + ("B" if (fill is not None and stroke is not None) else ("f" if fill is not None else "S")))
        self.ops.append("Q")

    def arc(self, c, r: float, a0: float, a1: float, **kw) -> None:
        """An arc counter-clockwise from ``a0`` to ``a1`` degrees (as short line pieces, 2° each)."""
        a1 = a1 if a1 > a0 else a1 + 360.0
        n = max(2, int(math.ceil((a1 - a0) / 2.0)) + 1)
        pts = [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))),
                c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]
        self.path(pts, **kw)

    # -- text -------------------------------------------------------------------------------------------------------
    def text(self, x: float, y: float, s: str, size: float = 8.0, bold: bool = False, align: str = "left",
             angle: float = 0.0, colour=(0, 0, 0)) -> None:
        """``s`` with its baseline at (x, y) mm, ``size`` points; ``align`` left / center / right along the
        baseline, turned ``angle`` degrees counter-clockwise."""
        s = str(s)
        if not s:
            return
        w = text_width(s, size, bold)
        dx = {"left": 0.0, "center": -w / 2.0, "right": -w}.get(align, 0.0)
        a = math.radians(angle)
        ca, sa = math.cos(a), math.sin(a)
        px, py = x + dx * ca, y + dx * sa
        self.ops.append("q BT")
        self.ops.append("%s %s %s rg" % tuple(_n(v) for v in _rgb(colour)))
        self.ops.append(f"/{FONTS['bold' if bold else 'regular']} {_n(size)} Tf")
        self.ops.append(f"{_n(ca)} {_n(sa)} {_n(-sa)} {_n(ca)} {_n(px * MM)} {_n(py * MM)} Tm")
        self.ops.append("(" + encode(s).decode("latin-1") + ") Tj")
        self.ops.append("ET Q")

    def lines(self, x: float, y: float, rows: list, size: float = 8.0, lead: float | None = None, **kw) -> float:
        """Several lines of text from (x, y) down; returns the y under the last."""
        lead = lead if lead is not None else size * 1.25 / MM
        for r in rows:
            self.text(x, y, r, size, **kw)
            y -= lead
        return y

    # -- pictures ---------------------------------------------------------------------------------------------------
    def image(self, name: str, x: float, y: float, w: float, h: float) -> None:
        """The picture ``name`` (``Document.add_image``) in the box (x, y, w, h) mm."""
        self.images.add(name)
        self.ops.append(f"q {_n(w * MM)} 0 0 {_n(h * MM)} {_n(x * MM)} {_n(y * MM)} cm /{name} Do Q")

    def content(self) -> bytes:
        return ("\n".join(self.ops) + "\n").encode("latin-1")


class Document:
    """A PDF file: pages and pictures; ``to_bytes`` writes it."""

    def __init__(self, title: str = "", author: str = "Fresing Render", subject: str = ""):
        self.pages: list[Page] = []
        self.imgs: dict = {}
        self.title, self.author, self.subject = title, author, subject

    def page(self, size=A4) -> Page:
        p = Page(*size)
        self.pages.append(p)
        return p

    def add_image(self, rgb: bytes, w: int, h: int) -> str:
        """An 8-bit RGB picture (``w`` x ``h``, rows top first, 3 bytes a pixel): its name for ``Page.image``."""
        rgb = bytes(rgb)
        if len(rgb) != int(w) * int(h) * 3:
            raise ValueError(f"a picture of {w} x {h} needs {w * h * 3} bytes, not {len(rgb)}")
        name = f"Im{len(self.imgs) + 1}"
        self.imgs[name] = (int(w), int(h), zlib.compress(rgb, 6))
        return name

    def to_bytes(self) -> bytes:
        if not self.pages:
            self.page()
        objs: list[bytes] = []

        def add(body: bytes) -> int:
            objs.append(body)
            return len(objs)

        def stream(head: str, data: bytes) -> bytes:
            return (f"<< {head} /Length {len(data)} >>\nstream\n").encode("latin-1") + data + b"\nendstream"

        catalog = add(b"")                     # filled in last
        pages_id = add(b"")
        f1 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        f2 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        img_ids = {}
        for name, (w, h, data) in self.imgs.items():
            img_ids[name] = add(stream(f"/Type /XObject /Subtype /Image /Width {w} /Height {h} /ColorSpace /DeviceRGB "
                                       "/BitsPerComponent 8 /Filter /FlateDecode", data))
        kids = []
        for p in self.pages:
            data = zlib.compress(p.content(), 6)
            cid = add(stream("/Filter /FlateDecode", data))
            xo = " ".join(f"/{n} {img_ids[n]} 0 R" for n in sorted(p.images) if n in img_ids)
            res = f"/Font << /F1 {f1} 0 R /F2 {f2} 0 R >>" + (f" /XObject << {xo} >>" if xo else "")
            kids.append(add((f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {_n(p.w * MM)} {_n(p.h * MM)}] "
                             f"/Resources << {res} >> /Contents {cid} 0 R >>").encode("latin-1")))
        objs[pages_id - 1] = (f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>"
                              ).encode("latin-1")
        objs[catalog - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("latin-1")
        info = add(b"<< /Title " + text_string(self.title) + b" /Author " + text_string(self.author) + b" /Subject "
                   + text_string(self.subject) + b" /Producer (Fresing Render) >>")
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offs = []
        for i, body in enumerate(objs, start=1):
            offs.append(len(out))
            out += f"{i} 0 obj\n".encode("latin-1") + body + b"\nendobj\n"
        xref = len(out)
        out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("latin-1")
        out += b"".join(f"{o:010d} 00000 n \n".encode("latin-1") for o in offs)
        out += (f"trailer\n<< /Size {len(objs) + 1} /Root {catalog} 0 R /Info {info} 0 R >>\nstartxref\n{xref}\n%%EOF\n"
                ).encode("latin-1")
        return bytes(out)

    def write(self, path: str) -> str:
        import os
        tmp = path + ".part"
        with open(tmp, "wb") as fh:
            fh.write(self.to_bytes())
        os.replace(tmp, path)
        return path
