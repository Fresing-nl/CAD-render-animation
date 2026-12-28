"""Dragging a row of "Add to the animation" onto the time line (task 0856d), without Blender: the marks a panel's rows are
found by in its pixels, whose window is under the mouse, the words of a drag that has no step to show.

Blender's Python cannot ask where a button is, and an ordinary button says nothing before it is let go (study 0601, rule
5). So a thin cell stands at the end of every row; while the mouse is over the panel it holds a small icon of one exact
colour that says **which** row it is (``mark``). The drawing handler reads the panel's own pixels, finds them
(``find``), paints them over and knows every row's place (``row_box``) – the way of the lesson highlight (0062) and the side
panel's look (0481a).
"""

from __future__ import annotations

from dataclasses import dataclass

MAGIC = 232                  # the red of every mark; its green and blue say which row (steps of 8: 5 bits each)
MOST = 1024                  # rows that can be told apart
SPLIT = 0.76                 # of a row's buttons: the first one, when there is a second ("Together", "Back", "Fade")
LOW_PX = 8.0                 # px at UI scale 1: a time line lower than this is folded to its header (Blender leaves it 2 px)
START_PX = 3.0               # px at UI scale 1: moved this far, a press is a drag
OVER = 56.0                  # px at UI scale 1: past the time line's side by this much, the drag still holds on to it
REST_S = 30.0                # s without a move over the panel: the watch ends (Blender saves by itself only without one)
MIN_ROOM = 5.0               # px: ``core.anim_bars.ROW_MIN``

NO_ROOM = "the time line is too low to show it: press More rows on it, or click the row"
FOLDED = "The time line is folded: press More rows on it, or click the row"
STATUS = "Drag '{name}' onto the time line and let go · Shift: any frame · Esc: stop"


def mark(i: int) -> tuple:
    """The colour that says "row ``i``"."""
    return MAGIC + 4, (i % 32) * 8 + 4, (i // 32) * 8 + 4


SIGNS = {"": (), "ok": (((15, 17), (19, 22)), ((19, 22), (28, 10))), "bad": (((23, 7), (23, 18)), ((23, 25), (23, 25)))}
BAR = (2, 12)                # the mark in the icon's 32 columns; it is 28 of them high


def cell_image(i: int, sign: str = "", ink=(230, 230, 230)):
    """The icon in the cell of row ``i``: its mark as a bar at the left, beside it the tick ("ok") or the "!" ("bad") that
    stands there after a click. 32 x 32, rows from below, colours 0-1, premultiplied by alpha (Blender wants it so)."""
    import numpy as np
    img = np.zeros((32, 32, 4), np.float32)
    qx, qy = np.meshgrid(np.arange(32) + 0.5, np.arange(32) + 0.5)
    cover = np.zeros((32, 32), np.float32)
    for (ax, ay), (bx, by) in SIGNS[sign]:
        dx, dy = bx - ax, by - ay
        t = np.clip(((qx - ax) * dx + (qy - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
        cover = np.maximum(cover, np.clip(2.1 - np.hypot(qx - ax - t * dx, qy - ay - t * dy), 0, 1))
    for k in range(3):
        img[..., k] = cover * ink[k] / 255.0
    img[..., 3] = cover
    img = img[::-1].copy()
    img[2:30, BAR[0]:BAR[1]] = (*(c / 255.0 for c in mark(i)), 1.0)
    return img


def find(px, scale: float = 1.0, rows: int = MOST) -> dict:
    """{row: (x0, y0, x1, y1)} of the marks in a panel's pixels (px[y, x] = r, g, b(, a) as bytes, y up) that lists ``rows``
    rows; also of a row that is cut off at the panel's top or bottom, however little of its mark is left."""
    import numpy as np
    ys, xs = np.nonzero((px[:, :, 0] & 0xF8) == MAGIC)
    if not len(ys):
        return {}
    code = (px[ys, xs, 1] >> 3).astype(np.int32) + 32 * (px[ys, xs, 2] >> 3).astype(np.int32)
    whole, cut = {}, {}
    high, near = 0.8 * full_height(scale), 20 * scale
    for i in np.unique(code):
        if i >= rows:
            continue
        on = code == i
        x, y = xs[on], ys[on]
        x0, y0, x1, y1 = int(x.min()), int(y.min()), int(x.max()), int(y.max())
        # one small upright block, filled: anything else has that colour by chance
        if y1 - y0 + 1 <= near and x1 - x0 + 1 <= near / 2 and len(x) >= 0.8 * (x1 - x0 + 1) * (y1 - y0 + 1):
            (whole if y1 - y0 + 1 >= high else cut)[int(i)] = (x0, y0, x1, y1)
    left = sorted(b[0] for b in whole.values())
    for i, b in cut.items():                               # in the same column as the others
        if abs(b[0] - left[len(left) // 2]) <= 1 if left else b[0] > px.shape[1] / 2:
            whole[i] = b
    return whole


def edges(px, found: dict) -> list:
    """[(x0, y0, x1, y1)] at the panel's top and bottom where only the soft edge of a cut-off row's mark is left: too mixed
    to say which row, but coloured."""
    if not found:
        return []
    spot = sorted(found.values())[len(found) // 2]
    x0, x1, high, out = spot[0], spot[2], px.shape[0], []
    for y in (0, 1, 2, high - 3, high - 2, high - 1):
        r, g, b = (int(v) for v in px[y, (x0 + x1) // 2, :3])
        if max(r, g, b) - min(r, g, b) > 24 and r > 60 and not any(y0 <= y <= y1 for _x, y0, _x1, y1 in found.values()):
            out.append((x0, y, x1, y))
    return out


def full_height(scale: float) -> float:
    """px: a mark that is not cut off (28/32 of an icon of 16 px)."""
    return 14.0 * scale


def ground(px, spot, scale: float = 1.0) -> int:
    """The column beside a mark where the colour under it stands: at the right side of its cell."""
    return min(spot[0] + int(round(15.5 * scale)), px.shape[1] - 1)


def usual_height(found: dict, scale: float = 1.0) -> float:
    """px: how high the marks are here (a small one's soft edges are not counted by ``find``)."""
    high = sorted(b[3] - b[1] + 1 for b in found.values() if b[3] - b[1] + 1 >= 0.8 * full_height(scale))
    return high[len(high) // 2] if high else full_height(scale)


def row_box(px, spot, scale: float = 1.0, full: float | None = None) -> tuple:
    """A row's buttons (x0, y0, x1, y1) in the panel's pixels: from its mark to the left, as far as there is a button, read
    on a line over its text; as high as a button. ``full``: ``usual_height``."""
    import numpy as np
    unit = 20.0 * scale
    x0, y0, x1, y1 = spot
    mid, over = (y0 + y1) / 2.0, 0.36
    full = full_height(scale) if full is None else full
    if y1 - y0 + 1 < full:                           # cut off at the panel's edge: from the end that is there
        if mid > px.shape[0] / 2:
            mid, over = y0 + (full - 1) / 2, -0.36         # (… and the line under its text)
        else:
            mid = y1 - (full - 1) / 2
    low = int(np.floor(mid - unit / 2 + 0.5))
    high = low + int(round(unit)) - 1
    line = px[min(max(int(round(mid + over * unit)), 0), px.shape[0] - 1), :, :3].astype(np.int16)
    # the panel's own colour: right of the cell (which has a red one after a click that was refused)
    beside = line[x0 + int(round(18 * scale)):]
    there = np.abs(line - (np.median(beside, axis=0) if len(beside) > 2 else line[ground(px, spot, scale)])).max(axis=1) > 6
    end = max(x0 - 1 - int(round(3 * scale)), 0)           # (the cell's margin and the bar's place in the icon)
    while end > 0 and x0 - end < 8 * scale and not there[end]:
        end -= 1
    start, gap = end, 0
    while start - gap > 0 and gap <= 2:                    # (joined buttons have a one-pixel line between them)
        if there[start - gap - 1]:
            start, gap = start - gap - 1, 0
        else:
            gap += 1
    if not there[end] or end - start < 2 * unit:           # no plain button found: nearly the panel's width
        start, end = int(0.12 * px.shape[1]), x0 - 1
    return start, low, end, high


def side_at(box, scale: float = 1.0) -> float:
    """x where a row's second button begins (Blender takes its gap of 4 px off before it splits; measured at panels of
    250 to 720 px)."""
    return box[0] + SPLIT * (box[2] + 1 - box[0] - 4.0 * scale)


def inside(box, x: float, y: float) -> bool:
    return box[0] <= x <= box[2] and box[1] <= y <= box[3]


@dataclass(frozen=True)
class Win:
    """A window on the desktop: ``key``; its place and size (px, y up); ``above``: the key of the window it belongs to (it
    always lies over that one), None = a main window."""
    key: int
    x: int
    y: int
    width: int
    height: int
    above: int | None = None


def window_under(windows, pressed: int, x: float, y: float) -> int | None:
    """The key of the window under the mouse, which is at (x, y) of the ``pressed`` one. Of windows that lie over each other
    the one that belongs to the other wins; the pressed one before a stranger (nobody can ask which is in front)."""
    here = next((w for w in windows if w.key == pressed), None)
    if here is None:
        return None
    gx, gy = here.x + x, here.y + y
    hit = [w for w in windows if 0 <= gx - w.x < w.width and 0 <= gy - w.y < w.height]
    up = {w.key: w.above for w in windows}

    def depth(k) -> int:
        n = 0
        while up.get(k) is not None and n < len(up):
            k, n = up[k], n + 1
        return n
    return max(hit, key=lambda w: (depth(w.key), w.key == pressed)).key if hit else None


def whole_words(kind: str, name: str, more: str, at: str, start: bool = False) -> str:
    """Beside the mouse, for a row that is not ONE step (``ops_key_states.WHOLE``). ``at``: the moment ("3 s"); ``start``:
    it is the film's start."""
    if kind == "SCENE":
        return f"'{name}': the scene the film starts from" if start else f"All of '{name}' arrives at {at}"
    if kind == "SHOWN":
        return f"{f'What {name!r} shows' if name else 'Everything shown'} from {at}{', faded' if more == 'fade' else ''}"
    if kind == "LABEL":
        return f"The label '{name}' shows all the time" if more.endswith(":always") else \
            f"The label '{name}' during the step that is at work at {at}"
    if kind == "CARD":
        return f"The picture '{name}' at {at}"
    if kind == "MUSIC":
        return "The music off" if more == "off" else f"The music from {at}"
    what = "title card" if kind == "TITLE" else "end card"
    return f"The {what} off" if more == "off" else \
        f"The {what}: {'before the film starts' if kind == 'TITLE' else 'after its end'}"
