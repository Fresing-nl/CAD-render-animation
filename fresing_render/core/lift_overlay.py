"""Each crane's share over the video (task 0613d) – no Blender.

A film with a multi-crane lift shows a small panel at the bottom left: the lift's name, and per crane its share of the
load ("6.0 t · 50 %"), the use of its limit and its rope off plumb, with a bar under it – the same numbers as the bars
under the lift's slider (``blender/ui_lifting_multi.rows``) and on the 3D page. ``blender/video_lift.py`` reads the
slider's position at every frame; here the numbers become words (``bar``), and the words a layout (``items``: the
boxes and texts of ``finish_layout``), which the MP4 (as strips) and the camera view (drawn) both use."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import brand
from . import finish_layout as FL
from . import units_text as ut

TEXT = 0.026                       # text height, a part of the picture's height (the small label size)
TITLE = 0.85                       # the title's text, a part of the rows' text
MARGIN = 0.03                      # from the picture's edges, a part of its shorter side (as the logo)
PAD, TITLE_GAP, BAR_GAP, BAR_H, ROW_GAP = 0.7, 0.55, 0.3, 0.38, 0.65     # in text heights
MAX_WIDTH = 0.6                    # the panel is at most this part of the picture's width …
MAX_WIDTH_TALL = 0.94              # … in an upright or square picture
MIN_PX = 8
CAPTION_TOP = 0.15                 # with captions the panel stands above their band (a part of the height)
MAX_LIFTS = 2                      # panels of lifts at the same moment
AMBER, RED = (0.96, 0.65, 0.13), (0.90, 0.20, 0.16)
STATUS = {"amber": 1, "red": 2}
HANGS_T = 0.05                     # t: less than this on the hooks = the load stands
HOLD_S = 1.0                       # s: a load set down: the panel stays this long after the lift's last step


@dataclass(frozen=True)
class Bar:
    """One crane's row as shown: what does not change on screen does not change here (``runs``)."""
    text: str
    share: float                   # 0–1, rounded to the % shown
    status: int = 0                # 0 ok, 1 close to its limit, 2 over it


@dataclass(frozen=True)
class Group:
    """One lift: its title, its cranes' bars, and the widest a row can get (so the panel keeps its width)."""
    title: str
    bars: tuple
    widest: str = ""


def _line(crane: str, t: float, share: float, use, deg: float) -> str:
    u = "use –" if use is None or not math.isfinite(use) else f"use {use * 100:.0f} %"
    return f"{crane}   {ut.t(max(t, 0.0), 1)} · {share * 100:.0f} %   {u}   rope {ut.deg(abs(deg), 1)}"


def bar(row) -> Bar:
    """``row`` = (crane, share t, share 0–1, use 0–1 / nan / None, rope °, status word) – ``ui_lifting_multi.rows``."""
    crane, t, share, use, deg, st = row
    return Bar(_line(crane, t, share, use, deg), round(min(max(share, 0.0), 1.0), 2), STATUS.get(st, 0))


def group(name: str, rows) -> Group:
    rows = list(rows)
    if not hangs(rows):                          # the load stands: a few kg on one hook are no "100 %"
        rows = [(r[0], 0.0, 0.0, *r[3:]) for r in rows]
    total = sum(max(r[1], 0.0) for r in rows)
    top = max(total, 10.0)
    wide = max((_line(r[0], top, 1.0, 1.0, 10.0) for r in rows), key=len, default="")
    return Group(f"{name} – each crane's share", tuple(bar(r) for r in rows), wide)


def hangs(rows) -> bool:
    return sum(max(r[1], 0.0) for r in rows) >= HANGS_T


def max_width(size) -> float:
    return size[0] * (MAX_WIDTH if size[0] > size[1] else MAX_WIDTH_TALL)


def fit(size, groups, measure) -> tuple[int, float]:
    """(text size in pixels, the text's width): as large as ``TEXT`` asks, smaller when the widest row does not fit
    the picture. ``measure(text, px)`` → its width in pixels."""
    px = max(MIN_PX, round(size[1] * TEXT))
    while True:
        w = max([measure(g.widest or b.text, px) for g in groups for b in g.bars]
                + [measure(g.title, title_px(px)) for g in groups] + [1.0])
        if px <= MIN_PX or w + 2 * PAD * px <= max_width(size):
            return px, w
        px -= 1


def title_px(px: int) -> int:
    return max(MIN_PX, round(px * TITLE))


def base(fin: brand.Finishing, size, logo_wh=None) -> float:
    """The panel's lower edge: above the captions' band, and above a logo in the same corner."""
    m = round(MARGIN * min(size))
    y = float(m)
    if fin.captions_on:
        y = max(y, CAPTION_TOP * size[1])
    if fin.logo_on and fin.logo_corner == "BL" and logo_wh:
        _x, ly, _w, lh = brand.logo_box("BL", size[0], size[1], *logo_wh, fin.logo_size)
        y = max(y, ly + lh + m)
    return y


def items(fin: brand.Finishing, size, groups, px: int, width: float, logo_wh=None) -> list:
    """The panel as ``finish_layout`` items, the box first: Rects (the box, each bar's ground and its filled part) and
    Texts (each lift's title, one line per crane), in the brand kit's colours. The first Rect is the whole panel."""
    if not groups:
        return []
    ink, ground = FL.fg(fin), FL.bg(fin)
    tp = title_px(px)
    pad, x = PAD * px, float(round(MARGIN * min(size)))
    row_h = px * (1.0 + BAR_GAP + BAR_H)
    height = 2 * pad - ROW_GAP * px
    for g in groups:
        height += tp + TITLE_GAP * px + len(g.bars) * (row_h + ROW_GAP * px)
    y0 = base(fin, size, logo_wh)
    out: list = [FL.Rect(x, y0, width + 2 * pad, height, ground, FL.LABEL_BOX_ALPHA)]
    left, y = x + pad, y0 + height - pad                        # y = the top of what comes next
    for g in groups:
        out.append(FL.Text(g.title, left, y - tp / 2, tp, ink, 0.8, anchor="LEFT"))
        y -= tp + TITLE_GAP * px
        for b in g.bars:
            out.append(FL.Text(b.text, left, y - px / 2, px, ink, anchor="LEFT"))
            by = y - row_h
            out.append(FL.Rect(left, by, width, BAR_H * px, ink, 0.22))
            if b.share > 0.0:
                out.append(FL.Rect(left, by, width * b.share, BAR_H * px, (ink, AMBER, RED)[b.status], 0.95))
            y = by - ROW_GAP * px
    return out


def picture(rects) -> tuple[np.ndarray, tuple[int, int, int, int]]:
    """The Rects as one small picture ((h, w, 4) float, row 0 = bottom, straight alpha) and its box (x, y, w, h) in
    the video's picture – the first Rect holds all others."""
    r0 = rects[0]
    x, y = int(round(r0.x)), int(round(r0.y))
    w, h = max(1, int(round(r0.w))), max(1, int(round(r0.h)))
    img = np.zeros((h, w, 4), np.float32)
    for r in rects:
        c0, c1 = max(0, int(round(r.x - x))), min(w, int(round(r.x + r.w - x)))
        l0 = max(0, int(round(r.y - y)))
        l1 = min(h, max(l0 + 1, int(round(r.y + r.h - y))))
        part = img[l0:l1, c0:c1]
        under = part[..., 3:4] * (1.0 - r.alpha)
        a = r.alpha + under
        part[..., :3] = (np.asarray(r.rgb[:3], np.float32) * r.alpha + part[..., :3] * under) / np.maximum(a, 1e-6)
        part[..., 3:4] = a
    return img, (x, y, w, h)


def runs(track: dict, key) -> list:
    """[(first frame, last frame, key)] of the stretches of frames where ``key(track[frame])`` stays the same (None =
    nothing there): one strip each."""
    out: list = []
    for f in sorted(track):
        k = key(track[f])
        if k is None:
            continue
        if out and out[-1][2] == k and out[-1][1] == f - 1:
            out[-1] = (out[-1][0], f, k)
        else:
            out.append((f, f, k))
    return out
