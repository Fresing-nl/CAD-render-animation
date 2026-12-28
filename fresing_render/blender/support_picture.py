"""The load on its transporter seen from above, as a small picture for the panel (task 0889d): the bed, the wheel pairs, the outline of the load, its supports and
its centre of gravity. ``icon(scene, top)`` -> an icon id, 0 without a screen."""
from __future__ import annotations

import numpy as np

SIZE = 256
_S: dict = {"coll": None, "key": {}}


def draw(lay, rim, cog, spots, size: int = SIZE) -> np.ndarray:
    """(size, size, 4) RGBA, rows bottom to top; the front is on the left. Everything in the transporter's metres."""
    rim = np.asarray(rim, float).reshape(-1, 2)
    x = [lay.x0 - lay.pack_long, lay.x1 + lay.pack_long, *(rim[:, 0] if len(rim) else ())]
    y = [-lay.wide / 2, lay.wide / 2, *(rim[:, 1] if len(rim) else ())]
    mid = np.array([(min(x) + max(x)) / 2, (min(y) + max(y)) / 2])
    s = max(max(x) - min(x), max(y) - min(y)) * 1.06 / size
    J, K = np.meshgrid(np.arange(size), np.arange(size))
    X, Y = mid[0] - (J + .5 - size / 2) * s, mid[1] - (K + .5 - size / 2) * s
    out = np.zeros((size, size, 4), np.float32)

    def fill(where, colour, a=1.0):
        out[where, :3] = out[where, :3] * (1 - a) + np.array(colour) * a
        out[where, 3] = np.maximum(out[where, 3], a)
    for c in lay.ys:
        fill((X > lay.x0) & (X < lay.x1) & (np.abs(Y - c) < lay.t.width / 2), (.62, .25, .10))
        if lay.pack_long:
            fill((X > lay.x1) & (X < lay.x1 + lay.pack_long) & (np.abs(Y - c) < lay.t.width / 2), (.42, .43, .45))
    if lay.has_half:
        fill((X > lay.x0) & (X < lay.x1) & (np.abs(Y - lay.half_y) < lay.half_wide / 2), (.62, .25, .10))
    for q in lay.lines:
        fill((np.abs(X - q.x) < .32) & (np.abs(Y - q.y) < .5), (.02, .02, .02))
    if len(rim) > 2:
        lo, hi = {}, {}
        for a, b in rim:
            lo[a], hi[a] = min(b, lo.get(a, b)), max(b, hi.get(a, b))
        xs = np.array(sorted(lo))
        a, b = np.interp(X, xs, [lo[v] for v in xs]), np.interp(X, xs, [hi[v] for v in xs])
        inside = (X >= xs[0]) & (X <= xs[-1]) & (Y >= a) & (Y <= b)
        fill(inside, (.80, .84, .88), .16)
        edge = inside & ((Y - a < 1.6 * s) | (b - Y < 1.6 * s) | (X - xs[0] < 1.6 * s) | (xs[-1] - X < 1.6 * s))
        fill(edge, (.92, .94, .96))
    for px, py, a, b in spots:
        fill((np.abs(X - px) < max(a / 2, 1.5 * s)) & (np.abs(Y - py) < max(b / 2, 1.5 * s)), (.16, .42, .85))
    r = np.hypot(X - cog[0], Y - cog[1]) / s
    fill(r < 9, (1, 1, 1))
    fill((r < 7.5) & ((X > cog[0]) == (Y > cog[1])), (.05, .05, .05))
    return out


def spots(pieces) -> list:
    """What of the supports it shows: (x, y, long, wide)."""
    out = []
    for p in pieces:
        s = p.size
        if p.kind in ("stool", "tower"):
            out.append((p.at[0], p.at[1] + s.get("lean", 0), .5, .5))
        elif p.kind in ("saddle", "cradle"):
            out.append((p.at[0], p.at[1], s["long"], s["wide"]))
        elif p.kind == "cross":
            out.append((p.at[0], p.at[1], .18, s["long"]))
    return out


def icon(scene, top) -> int:
    from . import transporter as T, vehicle_supports as SU
    import bpy
    item, text = SU.item_of(scene, top), SU.kept(top)
    if bpy.app.background or item is None or "rim" not in text:
        return 0
    key = (top.get(SU.TEXT), item.top.get(T.V.TEXT), tuple(o.name for o in top.children))
    if _S["key"].get(top.name) != key or _S["coll"] is None:
        img = draw(T.machine(item.top)[0], text["rim"], text["cog"], spots(p for _o, p in SU.pieces_of(top)))
        if _S["coll"] is None:
            import bpy.utils.previews
            _S["coll"] = bpy.utils.previews.new()
        p = _S["coll"].get(top.name) or _S["coll"].new(top.name)
        p.image_size = p.icon_size = (SIZE, SIZE)
        p.image_pixels_float.foreach_set(img.ravel())
        p.icon_pixels_float.foreach_set(img.ravel())
        _S["key"][top.name] = key
    return _S["coll"][top.name].icon_id


def forget() -> None:
    if _S["coll"] is not None:
        import bpy.utils.previews
        bpy.utils.previews.remove(_S["coll"])
        _S["coll"] = None
    _S["key"].clear()


def register() -> None:
    pass


def unregister() -> None:
    forget()
