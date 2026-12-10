"""Assembly instructions as a PDF (task 0534, PROTOTYPE on the prep branch – never merged): ``core/pdf`` pages, no
Blender.

* **Page 1:** title, project, date, the whole assembly's picture, the parts list with item numbers (``instructions.bill``)
  and in which step each part is fitted. A long list goes on to the next page.
* **One page per step** (``per_page`` 1, or 2 steps a page): "Step k of n – Fit PULLEY and fasten", the picture, the
  step's parts as "item · count x name" lines.
* A footer on every page: project, "Assembly instructions", date, sheet k of n, "Made with Fresing Render".

Pictures: (rgb bytes, w, h) per step, or None (a grey box with the reason).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import pdf

GREY = (0.45, 0.45, 0.45)
LINE = (0.75, 0.75, 0.75)
HEAD = (0.93, 0.94, 0.95)
GREEN = (0.29, 0.45, 0.20)
M = 12.0                         # page margin, mm


@dataclass
class Info:
    title: str = "Assembly instructions"
    project: str = ""
    assembly: str = ""
    date: str = ""
    version: str = ""
    cover: tuple | None = None            # (rgb, w, h) of the whole assembly
    pictures: dict = field(default_factory=dict)   # step number -> (rgb, w, h)
    picture_note: str = "No picture"


def _footer(page, info: Info, k: int, n: int) -> None:
    page.line((M, 9.0), (page.w - M, 9.0), stroke=LINE, width=0.2)
    page.text(M, 5.0, f"{info.project} · {info.title}" + (f" · {info.assembly}" if info.assembly else ""), 7, colour=GREY)
    page.text(page.w / 2, 5.0, info.date, 7, align="center", colour=GREY)
    page.text(page.w - M, 5.0, f"Sheet {k} of {n} · Made with Fresing Render {info.version}".strip(), 7, align="right",
              colour=GREY)


def _picture(doc, page, pic, x, y, w, h, note: str) -> None:
    """``pic`` fitted into the box (x, y, w, h) keeping its shape; none: a grey box with ``note``."""
    if pic is None:
        page.rect(x, y, w, h, stroke=LINE, fill=(0.97, 0.97, 0.97))
        page.text(x + w / 2, y + h / 2, note, 9, align="center", colour=GREY)
        return
    rgb, pw, ph = pic
    s = min(w / pw, h / ph)
    dw, dh = pw * s, ph * s
    name = doc.add_image(rgb, pw, ph)
    page.image(name, x + (w - dw) / 2, y + (h - dh) / 2, dw, dh)


def _items(bill) -> dict:
    return {(ln.name, ln.file, ln.note): item for item, ln, _ in bill}


def _line_rows(page, x, y, width, lines, items, size=9.0) -> float:
    """Item · count x name rows from y down; returns the y under the last."""
    lead = size * 1.45 / pdf.MM
    for ln in lines:
        item = items.get((ln.name, ln.file, ln.note), "")
        page.circle((x + 3.0, y + 1.1), 2.6, stroke=GREEN, width=0.3)
        page.text(x + 3.0, y, str(item), 7, bold=True, align="center", colour=GREEN)
        text = f"{ln.count} x {ln.name}" + (f"  ({ln.note})" if ln.note else "")
        for i, row in enumerate(pdf.wrap(text, width - 9.0, size)):
            page.text(x + 8.0, y, row, size, bold=(i == 0 and False))
            y -= lead
        if ln.file:
            page.text(x + 8.0, y + lead * 0.35, ln.file, 6.5, colour=GREY)
            y -= lead * 0.55
    return y


def build(steps, bill, info: Info, paper: str = "A4", per_page: int = 1) -> pdf.Document:
    from .instructions import Step  # noqa: F401  (type only)
    size = pdf.PAPERS.get(paper, pdf.A4)
    doc = pdf.Document(title=f"{info.title} – {info.project}", subject=info.assembly)
    items = _items(bill)
    pages = []

    # page 1: title, cover picture, the parts list
    p = doc.page(size)
    pages.append(p)
    p.text(M, p.h - M - 6, info.title, 20, bold=True, colour=GREEN)
    p.text(M, p.h - M - 13, " · ".join(x for x in (info.assembly, info.project, info.date) if x), 10, colour=GREY)
    pic_w = p.w * 0.55
    _picture(doc, p, info.cover, M, 16.0, pic_w, p.h - M - 36.0, info.picture_note)
    x = M + pic_w + 8.0
    w = p.w - x - M
    y = p.h - M - 26.0
    p.text(x, y, f"Parts list · {len(bill)} different parts · {sum(ln.count for _, ln, _ in bill)} parts · "
                 f"{len(steps)} steps", 9, bold=True)
    y -= 6.0
    p.text(x, y, "Item · count x part", 7, colour=GREY)
    p.text(x + w, y, "Step", 7, align="right", colour=GREY)
    y -= 5.0
    for item, ln, nums in bill:
        if y < 18.0:                               # on to the next page
            p = doc.page(size)
            pages.append(p)
            y = p.h - M - 6.0
        p.circle((x + 3.0, y + 1.1), 2.6, stroke=GREEN, width=0.3)
        p.text(x + 3.0, y, str(item), 7, bold=True, align="center", colour=GREEN)
        p.text(x + 8.0, y, pdf.wrap(f"{ln.count} x {ln.name}", w - 22.0, 8.5)[0], 8.5)
        p.text(x + w, y, ", ".join(str(n) for n in nums[:4]) + (" …" if len(nums) > 4 else ""), 8, align="right")
        y -= 6.2

    # the steps
    n = len(steps)
    for i in range(0, n, per_page):
        p = doc.page(size)
        pages.append(p)
        chunk = steps[i:i + per_page]
        band = (p.h - M - 14.0) / len(chunk)
        for j, s in enumerate(chunk):
            top = p.h - M - j * band
            p.text(M, top - 7, f"Step {s.number}", 16, bold=True, colour=GREEN)
            p.text(M + 26.0, top - 7, f"of {n} · {s.title}", 11)
            pic_w = p.w * 0.62
            _picture(doc, p, info.pictures.get(s.number), M, top - band + 4.0, pic_w, band - 16.0, info.picture_note)
            x = M + pic_w + 8.0
            _line_rows(p, x, top - 18.0, p.w - x - M, s.lines, items)
    for k, pg in enumerate(pages):
        _footer(pg, info, k + 1, len(pages))
    return doc


def write(path: str, steps, bill, info: Info, paper: str = "A4", per_page: int = 1) -> str:
    return build(steps, bill, info, paper, per_page).write(path)
