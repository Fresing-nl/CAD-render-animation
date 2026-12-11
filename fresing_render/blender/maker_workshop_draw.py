"""What the Workshop tab's tools draw in the Surroundings maker's view (task 0620b; DESIGN §5 of prep P0620).

A POST_VIEW handler on the maker window's 3D view, on only while a tool needs it (``hold`` / ``release``) – nothing
runs while no tool is on. It draws over everything (no depth test), a little above the floor:

* the **chain** Draw walls is drawing: the walls it would make as outlines (their centre line by the side picked),
  the clicked points;
* the walls' **outlines** while a corner is dragged on a big model (the walls are made once, at the release), and
  while the plan is moved or turned under them (``plan_preview``: they follow it at the click);
* the **opening** Add opening would add: its span on the wall, red when it cannot go there;
* the **picked** item (``maker.pick``): a corner, a wall, an opening, a column or a room's outline.

The help line at the bottom stays 0619's (``maker_window.say``).
"""

from __future__ import annotations

import bpy

Z = 0.03                                   # m above the floor: over the plan (2 mm) and the floor slab's top (0)
ORANGE = (1.0, 0.55, 0.1, 1.0)
CYAN = (0.2, 0.85, 1.0, 1.0)
RED = (1.0, 0.25, 0.2, 1.0)
WHITE = (1.0, 1.0, 1.0, 0.9)

DRAW: dict = {"chain": [], "clicks": [], "thickness": 0.3, "outline": [], "opening": None, "plan": [],
              "point": None, "show_pick": True}
_HOLD: set = set()
_HANDLE: list = []
_PICK_CACHE: dict = {"key": None, "shapes": ()}
DRAWN = [0]                                # how often the handler drew (tests)


def hold(who: str) -> None:
    """A tool needs the drawing: the handler is added (once)."""
    _HOLD.add(who)
    if not _HANDLE:
        _HANDLE.append(bpy.types.SpaceView3D.draw_handler_add(draw_view, (), "WINDOW", "POST_VIEW"))
    redraw()


def release(who: str = "", everything: bool = False) -> None:
    """The tool is done: its drawing goes, and the handler when no tool needs it any more."""
    _HOLD.discard(who)
    if everything:
        _HOLD.clear()
    if who in ("draw", "corner", "opening", "column") or everything:
        DRAW.update(chain=[], clicks=[], outline=[], opening=None, point=None)
    if who == "plan" or everything:
        DRAW["plan"] = []
    if not _HOLD:
        while _HANDLE:
            try:
                bpy.types.SpaceView3D.draw_handler_remove(_HANDLE.pop(), "WINDOW")
            except (ValueError, RuntimeError):
                pass
    redraw()


def active() -> bool:
    return bool(_HANDLE)


def redraw() -> None:
    from . import maker_window
    maker_window.redraw()


def plan_preview(scene, place) -> None:
    """``maker_plan.PREVIEW``: Move / Turn show the plan at ``place`` for the moment – the walls' outlines are drawn
    where they will be when it is put down (None: the plan is back at its stored place)."""
    from ..core import workshop_draw as D
    from . import maker_plan, maker_workshop
    if place is None:
        if DRAW["plan"]:
            release("plan")
        return
    try:
        ws = maker_workshop.get(scene)
        was = maker_plan.placement(scene)
    except (AttributeError, ReferenceError):
        return
    if ws is None or was == place:
        if DRAW["plan"]:
            release("plan")
        return
    moved = {k: place.to_floor(*was.from_floor(float(x), float(y))) for k, (x, y) in ws.nodes.items()}
    DRAW["plan"] = D.outlines(ws, moved)
    hold("plan")


# --------------------------------------------------------------------------------------------------- the picked item

def _ring(c, r: float, n: int = 16) -> list:
    import math
    return [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def pick_shapes(scene) -> tuple:
    """The closed outlines that show the picked item (kept per stored text and pick)."""
    from ..core import workshop as W
    from ..core import workshop_draw as D
    from . import maker_workshop
    st = maker_workshop.state(scene)
    key = (st.workshop, st.pick)
    if _PICK_CACHE["key"] == key:
        return _PICK_CACHE["shapes"]
    shapes: list = []
    kind, ident, item = maker_workshop.picked(scene)
    ws = maker_workshop.get(scene)
    try:
        if item is None or ws is None:
            pass
        elif kind == "corner":
            shapes = [_ring(item, 0.35)]
        elif kind == "column":
            shapes = [_ring((item.x, item.y), 0.4, 4)]
        elif kind == "wall":
            one = W.Workshop(nodes=ws.nodes, walls=[item])
            shapes = D.outlines(one)
        elif kind == "opening":
            spec = W.opening_spec(ws, ident)
            (cx, cy), (ax, ay) = spec["centre"], spec["along"]
            h, t = spec["width"] / 2, spec["thickness"] / 2 + 0.1
            shapes = [[(cx - ax * h - ay * t, cy - ay * h + ax * t), (cx + ax * h - ay * t, cy + ay * h + ax * t),
                       (cx + ax * h + ay * t, cy + ay * h - ax * t), (cx - ax * h + ay * t, cy - ay * h - ax * t)]]
        elif kind == "room":
            for info in W.layout(ws):
                if info.room.id == ident:
                    shapes = [list(info.outline)]
                    break
    except Exception:  # noqa: BLE001 – a broken setting never stops the drawing
        shapes = []
    _PICK_CACHE.update(key=key, shapes=tuple(shapes))
    return _PICK_CACHE["shapes"]


# ------------------------------------------------------------------------------------------------------ the drawing

def _wall_quads(pts: list, thickness: float, closed: bool = False) -> list:
    from ..core import workshop as W
    from ..core import workshop_draw as D
    ws = W.Workshop(nodes={str(i): p for i, p in enumerate(pts)})
    n = len(pts)
    for i in range(n if closed and n > 2 else n - 1):
        ws.walls.append(W.Wall(f"w{i}", str(i), str((i + 1) % n), thickness))
    return D.outlines(ws)


def _under():
    """The dark under-line colour for texts and lines with no backing (task 0549a3); None = nothing to add."""
    try:
        from . import ui_colours
        return ui_colours.palette().under
    except Exception:  # noqa: BLE001 - no theme / no Blender: draw as before
        return None


def draw_view() -> None:
    from . import maker_window
    ctx = bpy.context
    if not maker_window.is_view(ctx):
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    DRAWN[0] += 1
    region = ctx.region
    line = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    fill = gpu.shader.from_builtin("UNIFORM_COLOR")
    scale = ctx.preferences.system.ui_scale or 1.0
    under = _under()

    def loops(shapes, col, width=2.0):
        if not shapes:
            return
        pos = []
        for sh in shapes:
            for a, b in zip(sh, sh[1:] + sh[:1]):
                pos += [(a[0], a[1], Z), (b[0], b[1], Z)]
        line.uniform_float("viewportSize", (region.width, region.height))
        if under is not None:
            line.uniform_float("lineWidth", (width + 4.0) * scale)
            line.uniform_float("color", under)
            batch_for_shader(line, "LINES", {"pos": pos}).draw(line)
        line.uniform_float("lineWidth", width * scale)
        line.uniform_float("color", col)
        batch_for_shader(line, "LINES", {"pos": pos}).draw(line)

    def tint(shapes, col):
        tris = []
        for sh in shapes:
            for k in range(1, len(sh) - 1):
                tris += [(sh[0][0], sh[0][1], Z), (sh[k][0], sh[k][1], Z), (sh[k + 1][0], sh[k + 1][1], Z)]
        if tris:
            fill.uniform_float("color", col)
            batch_for_shader(fill, "TRIS", {"pos": tris}).draw(fill)

    gpu.state.blend_set("ALPHA")
    gpu.state.depth_test_set("NONE")
    try:
        if DRAW["plan"]:
            loops(DRAW["plan"], WHITE, 1.5)
        if DRAW["show_pick"] and ctx.scene is not None:
            shapes = pick_shapes(ctx.scene)
            tint([s for s in shapes if len(s) > 2], (0.2, 0.85, 1.0, 0.18))
            loops(list(shapes), CYAN, 3.0)
        if DRAW["outline"]:
            loops(DRAW["outline"], ORANGE, 2.0)
        if DRAW["chain"]:
            quads = _wall_quads(DRAW["chain"], DRAW["thickness"], DRAW.get("closed", False))
            tint(quads, (1.0, 0.55, 0.1, 0.25))
            loops(quads, ORANGE, 2.0)
        if DRAW["clicks"]:
            loops([_ring(p, 0.12, 8) for p in DRAW["clicks"]], ORANGE, 2.0)
        op = DRAW["opening"]
        if op is not None:
            (a, b), t, bad = op
            import math
            L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            h = t / 2 + 0.15
            quad = [(a[0] - uy * h, a[1] + ux * h), (b[0] - uy * h, b[1] + ux * h), (b[0] + uy * h, b[1] - ux * h),
                    (a[0] + uy * h, a[1] - ux * h)]
            col = RED if bad else CYAN
            tint([quad], (col[0], col[1], col[2], 0.35))
            loops([quad], col, 2.5)
        if DRAW["point"] is not None:
            loops([_ring(DRAW["point"], 0.25, 4)], CYAN, 2.5)
    finally:
        gpu.state.depth_test_set("NONE")
        gpu.state.blend_set("NONE")
