"""Many short names drawn at once (task 0856c): every name stands once on ONE picture on the graphics card, and a redraw
draws pieces of that picture in ONE go.

Why: ``blf.draw`` is a draw call of its own for every text – 0.14 ms each without a graphics card (Mesa's software
renderer, 4-core web machine: 60 names 8.4 ms), so a time line with 60 names could never be drawn in 2 ms. The sheet is
made again only when a name comes that is not on it, or the size changes. Anything wrong with it: the names are drawn
one by one with ``blf``.

``draw(items, size, colour)``: items = (text, x, y, x0, x1, y0, y1) in px of the region – the text's left end on its base
line, and the box it is cut off at.
"""

from __future__ import annotations

import math

import bpy

SHEET_W = 1024          # px: names stand beside each other in lines this wide
MOST = 400              # names a sheet takes; more on one drawing: the rest one by one
_SHEET = {"size": 0.0, "at": {}, "off": None, "w": 1, "h": 1, "bad": False}


def _measure(text: str, size: float) -> float:
    import blf
    blf.size(0, size)
    return blf.dimensions(0, text)[0]


def _places(texts, size: float, wide) -> tuple[dict, int]:
    """{text: (x, y of its line's bottom, width)} on a sheet and the sheet's height."""
    line = int(math.ceil(size * 1.7))
    x = y = 0
    out = {}
    for t in texts:
        w = min(int(math.ceil(wide(t, size))) + 4, SHEET_W)
        if x + w > SHEET_W:
            x, y = 0, y + line
        out[t] = (x, y, w)
        x += w
    return out, y + line


def _base(size: float) -> int:
    """The base line over a line's bottom."""
    return int(math.ceil(size * 0.45))


def _make(texts, size: float) -> None:
    import blf
    import gpu
    from mathutils import Matrix
    places, h = _places(texts, size, _measure)
    free()
    off = gpu.types.GPUOffScreen(SHEET_W, h)
    with off.bind():
        gpu.state.active_framebuffer_get().clear(color=(1.0, 1.0, 1.0, 0.0))
        with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
            gpu.matrix.load_matrix(Matrix.Identity(4))
            gpu.matrix.load_projection_matrix(Matrix(((2.0 / SHEET_W, 0, 0, -1), (0, 2.0 / h, 0, -1), (0, 0, -1, 0),
                                                      (0, 0, 0, 1))))
            gpu.state.blend_set("ALPHA")
            blf.size(0, size)
            blf.color(0, 1.0, 1.0, 1.0, 1.0)
            for t, (x, y, _w) in places.items():
                blf.position(0, x + 1, y + _base(size), 0)
                blf.draw(0, t)
            gpu.state.blend_set("NONE")
    _SHEET.update(size=size, at=places, off=off, w=SHEET_W, h=h)


def free() -> None:
    off, _SHEET["off"] = _SHEET["off"], None
    _SHEET.update(size=0.0, at={})
    if off is not None:
        try:
            off.free()
        except Exception:  # noqa: BLE001 - Blender is quitting
            pass


def quads(items, at: dict, size: float, w: float, h: float) -> tuple[list, list, list]:
    """(positions, places on the sheet, triangles) of the pieces of ``items`` inside their boxes."""
    pos, uv, idx = [], [], []
    for text, x, y, x0, x1, y0, y1 in items:
        sx, sy, sw = at[text]
        left, bottom = round(x) - 1, round(y) - _base(size)         # where the name's piece of the sheet would lie
        a, b = max(left, x0), min(left + sw, x1)
        c, d = max(bottom, y0), min(bottom + math.ceil(size * 1.7), y1)
        if b <= a or d <= c:
            continue
        n = len(pos)
        pos += [(a, c), (b, c), (b, d), (a, d)]
        u0, u1 = (sx + a - left) / w, (sx + b - left) / w
        v0, v1 = (sy + c - bottom) / h, (sy + d - bottom) / h
        uv += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        idx += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    return pos, uv, idx


def _one_by_one(items, size: float, colour) -> None:
    import blf
    blf.size(0, size)
    blf.color(0, *colour)
    blf.enable(0, blf.CLIPPING)
    try:
        for text, x, y, x0, x1, y0, y1 in items:
            blf.clipping(0, x0, y0, x1, y1)
            blf.position(0, x, y, 0)
            blf.draw(0, text)
    finally:
        blf.disable(0, blf.CLIPPING)


def draw(items, size: float, colour) -> None:
    """Draws the names (see the top). Few of them, or no sheet to be had: one by one."""
    if not items:
        return
    texts = list(dict.fromkeys(i[0] for i in items))
    if _SHEET["bad"] or len(items) < 4 or len(texts) > MOST or bpy.app.background:
        _one_by_one(items, size, colour)
        return
    try:
        if _SHEET["off"] is None or _SHEET["size"] != size or any(t not in _SHEET["at"] for t in texts):
            _make(texts, size)
        _draw_sheet(items, size, colour)
    except Exception as exc:  # noqa: BLE001 - the names themselves must not depend on it
        print("Fresing Render: the names' sheet (drawn one by one instead):", exc)
        _SHEET["bad"] = True
        _one_by_one(items, size, colour)


def _draw_sheet(items, size, colour) -> None:
    import gpu
    from gpu_extras.batch import batch_for_shader
    pos, uv, idx = quads(items, _SHEET["at"], size, _SHEET["w"], _SHEET["h"])
    if not pos:
        return
    sh = gpu.shader.from_builtin("IMAGE_COLOR")
    batch = batch_for_shader(sh, "TRIS", {"pos": pos, "texCoord": uv}, indices=idx)
    gpu.state.blend_set("ALPHA")
    sh.bind()
    sh.uniform_float("color", colour)
    sh.uniform_sampler("image", _SHEET["off"].texture_color)
    batch.draw(sh)
    gpu.state.blend_set("NONE")
