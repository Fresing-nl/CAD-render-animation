"""Assembly instructions as a PDF (task 0534): ``core/pdf`` pages, no Blender.

* **Page 1:** title, project, date, the whole assembly's picture, the parts list with item numbers (``instructions.bill``)
  and in which step each part is fitted. A long list goes on to the next page.
* **One page per step** (``per_page`` 1, or 2 steps a page): "Step k of n – Fit PULLEY and fasten", the picture, the
  step's parts as "item · count x name" lines.
* A footer on every page: project, "Assembly instructions", date, sheet k of n, "Made with Fresing Render".

Pictures: (rgb bytes, w, h) per step, or None (a grey box with the reason). **Item balloons** (the owner's pick Q5):
per step [(item, x, y)] – the new pieces' middles in the picture, 0 … 1 from its bottom left – drawn as numbered
circles beside the piece with a leader line to it, the same numbers as page 1's parts list; never off the picture.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import pdf
from .instructions import items_of, line_key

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
    balloons: dict = field(default_factory=dict)   # step number -> [(item, x, y)] (0 … 1 in the picture)
    picture_note: str = "No picture"


def _footer(page, info: Info, k: int, n: int) -> None:
    page.line((M, 9.0), (page.w - M, 9.0), stroke=LINE, width=0.2)
    page.text(M, 5.0, f"{info.project} · {info.title}" + (f" · {info.assembly}" if info.assembly else ""), 7, colour=GREY)
    page.text(page.w / 2, 5.0, info.date, 7, align="center", colour=GREY)
    page.text(page.w - M, 5.0, f"Sheet {k} of {n} · Made with Fresing Render {info.version}".strip(), 7, align="right",
              colour=GREY)


def _picture(doc, page, pic, x, y, w, h, note: str):
    """``pic`` fitted into the box (x, y, w, h) keeping its shape; none: a grey box with ``note``. Returns the drawn
    box (x, y, w, h) or None."""
    if pic is None:
        page.rect(x, y, w, h, stroke=LINE, fill=(0.97, 0.97, 0.97))
        page.text(x + w / 2, y + h / 2, note, 9, align="center", colour=GREY)
        return None
    rgb, pw, ph = pic
    s = min(w / pw, h / ph)
    dw, dh = pw * s, ph * s
    name = doc.add_image(rgb, pw, ph)
    page.image(name, x + (w - dw) / 2, y + (h - dh) / 2, dw, dh)
    page.rect(x + (w - dw) / 2, y + (h - dh) / 2, dw, dh, stroke=LINE, width=0.2)
    return (x + (w - dw) / 2, y + (h - dh) / 2, dw, dh)


BALLOON_R = 3.2                  # mm
BALLOON_OUT = 13.0               # mm from the piece's middle, away from the picture's middle


def balloon_places(points, box, r: float = BALLOON_R, out: float = BALLOON_OUT) -> list:
    """[(item, (px, py), (bx, by))]: each point (item, x, y – 0 … 1 in the picture) in mm on the page and where its
    balloon goes – out from the picture's middle, inside the picture by its radius, never on another balloon."""
    bx0, by0, bw, bh = box
    cx, cy = bx0 + bw / 2.0, by0 + bh / 2.0
    lo_x, hi_x = bx0 + r + 0.5, bx0 + bw - r - 0.5
    lo_y, hi_y = by0 + r + 0.5, by0 + bh - r - 0.5
    placed: list = []
    res = []
    for item, x, y in points:
        px = bx0 + min(1.0, max(0.0, float(x))) * bw
        py = by0 + min(1.0, max(0.0, float(y))) * bh
        dx, dy = px - cx, py - cy
        n = (dx * dx + dy * dy) ** 0.5
        if n < 1e-6:
            dx, dy, n = 0.7, 0.7, 1.0
        ux, uy = dx / n, dy / n
        best = None
        for k in range(24):                       # out from the middle, then round the piece until it is free
            a = math.atan2(uy, ux) + (k // 2 + k % 2) * (0.45 if k % 2 else -0.45)
            d = out * (1.0 + 0.25 * (k // 8))
            qx = min(hi_x, max(lo_x, px + d * math.cos(a)))
            qy = min(hi_y, max(lo_y, py + d * math.sin(a)))
            if all((qx - ox) ** 2 + (qy - oy) ** 2 >= (2.2 * r) ** 2 for ox, oy in placed):
                best = (qx, qy)
                break
        if best is None:
            best = (min(hi_x, max(lo_x, px + out * ux)), min(hi_y, max(lo_y, py + out * uy)))
        placed.append(best)
        res.append((item, (px, py), best))
    return res


def _balloons(page, box, points) -> None:
    for item, (px, py), (bx, by) in balloon_places(points, box):
        dx, dy = px - bx, py - by
        n = (dx * dx + dy * dy) ** 0.5
        if n > BALLOON_R:
            page.line((bx + dx / n * BALLOON_R, by + dy / n * BALLOON_R), (px, py), stroke=GREEN, width=0.35)
        page.circle((px, py), 0.6, stroke=GREEN, fill=GREEN, width=0.2)
        page.circle((bx, by), BALLOON_R, stroke=GREEN, fill=(1, 1, 1), width=0.45)
        page.text(bx, by - 1.2, str(item), 8, bold=True, align="center", colour=GREEN)


def _items(bill) -> dict:
    return items_of(bill)


def _wrap(text, width, size):
    """Wrap words, splitting a long unspaced identifier at character boundaries."""
    rows = []
    for line in pdf.wrap(text, width, size):
        start, used = 0, 0.0
        for i, char in enumerate(line):
            advance = pdf.text_width(char, size)
            if used + advance > width and i > start:
                rows.append(line[start:i])
                start, used = i, 0.0
            used += advance
        rows.append(line[start:])
    return rows


def _line_rows(page, x, y, width, lines, items, size=9.0, bottom: float = 14.0) -> float:
    """Item · count x name rows from y down to ``bottom``; returns the y under the last."""
    lead = size * 1.45 / pdf.MM
    for k, ln in enumerate(lines):
        if y < bottom + lead:
            page.text(x + 8.0, y, f"… and {len(lines) - k} more (see the parts list)", size - 1, colour=GREY)
            return y - lead
        item = items.get(line_key(ln), "")
        text = f"{ln.count} x {ln.name}" + (f"  ({ln.note})" if ln.note else "")
        rows = _wrap(text, width - 9.0, size)
        files = _wrap(ln.file, width - 9.0, 6.5) if ln.file else []
        if y - lead * (len(rows) + 0.8 * len(files) - 1) < bottom:
            page.text(x + 8.0, y, f"Item {item} onwards: see parts list", size - 1, colour=GREY)
            return y - lead
        page.circle((x + 3.0, y + 1.1), 2.6, stroke=GREEN, width=0.3)
        page.text(x + 3.0, y, str(item), 7, bold=True, align="center", colour=GREEN)
        for row in rows:
            page.text(x + 8.0, y, row, size)
            y -= lead
        for row in files:
            page.text(x + 8.0, y, row, 6.5, colour=GREY)
            y -= lead * 0.8
    return y


def build(steps, bill, info: Info, paper: str = "A4", per_page: int = 1) -> pdf.Document:
    size = pdf.PAPERS.get(paper, pdf.A4)
    per_page = 2 if int(per_page) == 2 else 1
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

    def continuation():
        page = doc.page(size)
        pages.append(page)
        top = page.h - M - 6.0
        page.text(M, top, "Parts list (continued)", 9, bold=True)
        return page, M, page.w - 2 * M, top - 8.0

    lead = 4.5
    for item, ln, nums in bill:
        text = f"{ln.count} x {ln.name}"
        steps_text = ", ".join(str(n) for n in nums[:4]) + (" …" if len(nums) > 4 else "")
        gap = max(22.0, 11.0 + pdf.text_width(steps_text, 8))
        rows = _wrap(text, w - gap, 8.5)
        if y - lead * (len(rows) - 1) < 18.0:
            p, x, w, y = continuation()
            rows = _wrap(text, w - gap, 8.5)
        for i, row in enumerate(rows):
            # Only a single identifier taller than a full sheet can cross a page.
            continued = y < 18.0
            if continued:
                p, x, w, y = continuation()
            if i == 0 or continued:
                p.circle((x + 3.0, y + 1.1), 2.6, stroke=GREEN, width=0.3)
                p.text(x + 3.0, y, str(item), 7, bold=True, align="center", colour=GREEN)
                p.text(x + w, y, steps_text, 8, align="right")
            p.text(x + 8.0, y, row, 8.5)
            y -= lead
        y -= 6.2 - lead

    # the steps
    n = len(steps)
    for i in range(0, n, per_page):
        p = doc.page(size)
        pages.append(p)
        chunk = steps[i:i + per_page]
        band = (p.h - M - 14.0) / len(chunk)
        for j, s in enumerate(chunk):
            top = p.h - M - j * band
            head = f"Step {s.number}"
            p.text(M, top - 7, head, 16, bold=True, colour=GREEN)
            p.text(M + pdf.text_width(head, 16, bold=True) + 3.0, top - 7, f"of {n} · {s.title}", 11)
            pic_w = p.w * 0.62
            box = _picture(doc, p, info.pictures.get(s.number), M, top - band + 4.0, pic_w, band - 16.0,
                           info.picture_note)
            if box is not None and info.balloons.get(s.number):
                _balloons(p, box, info.balloons[s.number])
            x = M + pic_w + 8.0
            _line_rows(p, x, top - 18.0, p.w - x - M, s.lines, items, bottom=top - band + 4.0)
    for k, pg in enumerate(pages):
        _footer(pg, info, k + 1, len(pages))
    return doc


def write(path: str, steps, bill, info: Info, paper: str = "A4", per_page: int = 1) -> str:
    return build(steps, bill, info, paper, per_page).write(path)
