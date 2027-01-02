"""The animation's steps as bars on Blender's time line (task 0480d, study 0480 picks D + E): the drawing, the hit
test, and the scrub of one step.

A ``POST_PIXEL`` handler of the Dope Sheet (the app's time line is a Dope Sheet in Timeline mode) draws the active
animation's switched-on steps as bars, packed into rows (``core/anim_bars.py``). Blender draws its frame cursor after
it (the time scrub is the region's overlay), and while playing it redraws only that overlay – the bars cost nothing
then. The drawing reads the steps list only, never the scene's objects (the 100k ship's rule).

``ops_anim_bars.py`` takes a press on a bar (move, stretch, scrub) and the mouse moves over the time line (the hover
line); a press anywhere else goes to Blender as before.

Scrub one step (pick E): the frame follows the mouse inside that step's frames. In a built animation whose steps have
not changed since the Build, everything the other steps move with recorded joint windows (task 0527) and the
animation camera (when this step is not a camera step) stays as it was at the step's start; otherwise the plain frame
inside the step is shown (``Scrub.mode``).

**Moves / States** (task 0856c, ``scene.fresing.bars_view``): States draws the same steps as what is reached – a key at a
state's end with its name (``core.lay_out_states``), a colour per kind of track. A drag there writes nothing until its
release: what it would do is a **ghost** (``show_ghost`` / ``hide_ghost``; for a thing that is not there yet:
``ghost_new``), drawn in both ways of drawing. tasks/0856/BARS-API.md says how 0856d uses it.
"""

from __future__ import annotations

import dataclasses

import bpy

from ..core import anim_bars as core
from ..core import ui_colours as U
from . import name_sheet

# What is drawn on top of the bars, set by the operators (never by the drawing): the bar under the mouse, the bar
# being dragged or scrubbed, and the frame the scrub shows.
# States also: the ghost of a drag, and why the bar under the mouse cannot be dragged ("why").
STATE = {"hover": None, "busy": None, "part": None, "mouse": None, "area": 0, "frame": None, "said": "", "ghost": None,
         "why": ""}

INK_NAME = (1.0, 1.0, 1.0, 0.95)       # names, today's
INK_HANDLE = (1.0, 1.0, 1.0, 0.55)
INK_END = (1.0, 1.0, 1.0, 0.30)
INK_OUTLINE = (1.0, 1.0, 1.0, 0.9)
INK_HINT = (0.85, 0.85, 0.85, 0.9)

# States: a colour per kind of track (the machine, the camera, parts taken apart, the rest), on a dark and a light theme
TRACK_DARK = {"motion": (0.22, 0.44, 0.66), "camera": (0.52, 0.36, 0.66), "apart": (0.66, 0.44, 0.18),
              "rest": (0.42, 0.46, 0.48)}
TRACK_LIGHT = {"motion": (0.10, 0.27, 0.45), "camera": (0.34, 0.18, 0.47), "apart": (0.45, 0.26, 0.05),
               "rest": (0.25, 0.28, 0.30)}
EXTRA_TRACK = {"LABEL": "camera", "MUSIC": "apart"}      # what is no step (``film_extras``); the cards: the calm "rest"
TRACK_OF = {"motion": "motion", "motor": "motion", "drive": "motion", "camera": "camera", "xview": "apart",
            "parts": "apart"}
MOVE_A, PLAY_A, HOLD_A, GHOST_A = 0.55, 0.90, 0.95, 0.40      # how solid: a move, what plays, a hold's line, a ghost
KEY_INK = (0.95, 0.95, 0.95, 1.0)
KEY_EDGE = (0.08, 0.08, 0.08, 1.0)
NO_INK = (1.0, 0.42, 0.32, 1.0)                               # the line of a drop that is refused


def ink(g=None) -> dict:
    """The drawn-on-the-ground colours (names, handles, outline, hint) on the time line's ground; today's on Dark.
    Asked once per draw call, never kept."""
    if g is None:
        try:
            from . import ui_colours
            g = ui_colours.ground()
        except Exception:  # noqa: BLE001 - no theme: today's values
            g = U.DARK
    return {k: U.on_ground_text(g, v, "timeline") for k, v in
            (("name", INK_NAME), ("handle", INK_HANDLE), ("end", INK_END), ("outline", INK_OUTLINE),
             ("hint", INK_HINT))}


# a sign per kind, drawn in the bar before its name (a draw handler cannot draw Blender's own icons)
KIND_SIGN = {"JOINT": "↻", "MOTOR": "⟳", "CYLINDER": "⇔", "MECHANISM": "⇕", "POSE": "◆", "CAMERA": "◉",
             "SHOW": "●", "HIDE": "○", "FADE_OUT": "◐", "FADE_IN": "◑", "GCODE": "≡", "SEQUENCE": "✣",
             "WEATHER": "☁", "CAD": "↺", "VESSEL": "≈", "LEAD": "▸", "DRIVE": "➔",
             "CAMERA_MOVE": "◉", "LABEL": "¶", "CARD": "▣", "TITLE": "▣", "ENDCARD": "▣", "MUSIC": "♪"}

GREY = (0.52, 0.52, 0.52, 0.50)
HINT = "Drag the time line's top edge up to see all {n} steps"
HINT_EXTRAS = "Labels, cards, music: drag the time line's top edge up"     # (task 0856g)
HINT_MORE = "More rows shows all {n} steps"                                # (task 0856f: while the button is there)
HINT_EXTRAS_MORE = "More rows shows labels, cards and music"
_DRAW = [None]
_SHADER = [None]


def is_on(scene) -> bool:
    return scene is not None and bool(getattr(scene.fresing, "anim_bars", True))


def is_timeline(area) -> bool:
    return area is not None and area.type == "DOPESHEET_EDITOR" and getattr(area, "ui_type", "") == "TIMELINE"


def is_states(scene) -> bool:
    """Are the steps drawn as States (what is reached) and not as Moves?"""
    return getattr(scene.fresing, "bars_view", core.MOVES) == core.STATES


def anim_of(scene):
    from . import animation
    return animation.active(scene)


def bars_of(scene, a) -> list:
    """The switched-on steps of ``a`` as bars, with their worked-out times (``animation.step_times_of``)."""
    from . import animation
    out = []
    for i, (b, t) in enumerate(zip(a.blocks, animation.step_times_of(a))):
        if not b.enabled:
            continue
        out.append(core.Bar(index=i, start=t.start, duration=t.duration, label=animation.block_label(b, scene),
                            kind=b.kind, instant=animation.is_instant(b), with_above=b.start_rule == "WITH",
                            selected=i == a.blocks_index))
    return out


def state_name(b, label: str) -> str:
    """What a key is called: the step's own Label, what its kind says is reached, else its name in the list."""
    from . import steps
    k = steps.get(b.kind)
    line = k.time_line if k is not None else None
    return b.name or (line.name_of(b) if line is not None and line.name_of is not None else "") or label


def state_bars(scene, a) -> list:
    """The switched-on steps with what each is on the time line (``key_states.keys``): the bars of States."""
    from . import key_states, steps
    out = []
    for k in key_states.keys(scene, a):
        b, kind = a.blocks[k.index], steps.get(k.kind)
        line = kind.time_line if kind is not None else None
        out.append(core.Bar(index=k.index, start=k.start, duration=max(0.0, k.end - k.start),
                            label=state_name(b, k.label), kind=k.kind, instant=k.instant,
                            selected=k.index == a.blocks_index, role=k.role, track=k.track,
                            covers=tuple(tuple(c) for c in line.covers_of(scene, b)) if line is not None else (),
                            fixed=kind is not None and kind.length != steps.LASTS))
    return out


def scale() -> float:
    return bpy.context.preferences.system.ui_scale or 1.0


class View:
    """Seconds ↔ the time line region's x, for one animation (its frame rate)."""

    def __init__(self, region, fps: int):
        self.v2d = region.view2d
        self.fps = fps
        x0, _ = self.v2d.view_to_region(0.0, 0.0, clip=False)
        x1, _ = self.v2d.view_to_region(100.0, 0.0, clip=False)
        self.px_per_frame = (x1 - x0) / 100.0 or 1.0
        self.x_frame0 = x0

    def x_of(self, seconds: float) -> float:
        return self.x_frame0 + core.to_frame(seconds, self.fps) * self.px_per_frame

    def frame_of_x(self, x: float) -> float:
        return (x - self.x_frame0) / self.px_per_frame

    def seconds_of_x(self, x: float) -> float:
        return (self.frame_of_x(x) - 1.0) / self.fps

    @property
    def px_per_s(self) -> float:
        return self.px_per_frame * self.fps


_BARS = {"key": None, "at": 0.0, "bars": None, "hold": None, "rows": None, "rows_key": None}
FRESH_STATES_S = 2.0              # s: the same for States, whose key also sees the names (``_words_of``): 3 ms for 60 steps
FRESH_S = 0.5                     # s: the cached bars are worked out again at least this often (a renamed joint …)


def _key(a):
    """What the bars depend on, read in a few calls (``foreach_get``), never step by step: the steps' typed starts and
    lengths hold the worked-out times (``animation.resolve_times`` writes them at every change)."""
    import array
    n = len(a.blocks)
    f = array.array("f", bytes(4 * n))
    d = array.array("f", bytes(4 * n))
    e = array.array("b", bytes(n))
    a.blocks.foreach_get("start", f)
    a.blocks.foreach_get("duration", d)
    a.blocks.foreach_get("enabled", e)
    return a.as_pointer(), a.fps, a.blocks_index, n, f.tobytes(), d.tobytes(), e.tobytes()


def _words_of(a) -> tuple:
    """What a state's name and row mostly come from (0.1 ms for 60 steps): another pose picked shows at once."""
    return tuple((b.kind, b.name, b.pose, b.joint, b.camera_mode, b.xview, b.xview_to, b.start_rule, b.length_rule)
                 for b in a.blocks)


def cached_bars(scene, a) -> list:
    """``bars_of`` / ``state_bars`` for the drawing and the hover (0.3–0.5 ms in the app for 30 steps: a quarter of the budget), kept
    while nothing above changed and for at most ``FRESH_S``."""
    import time
    states = is_states(scene)
    key = (states, *_key(a), _words_of(a) if states else None)
    now = time.monotonic()
    if _BARS["key"] != key or now - _BARS["at"] > (FRESH_STATES_S if states else FRESH_S):
        bars = state_bars(scene, a) if states else bars_of(scene, a)
        if _BARS["key"] == key and bars == _BARS["bars"]:       # (nothing changed: its rows and holds stay good)
            _BARS["at"] = now
            return _BARS["bars"]
        _BARS.update(key=key, at=now, bars=bars, rows_key=None,
                     hold=core.holds(bars, max((b.end for b in bars), default=0.0)) if states else None)
    return _BARS["bars"]


def _rows(bars, view, height: float, s: float, extra_rows: int = 0) -> tuple:
    """(the rows of the kept bars, the rows there are for what is no step), worked out again when the time line's
    height or zoom changed."""
    key = (round(view.px_per_s, 3), height, s, extra_rows)
    if _BARS["rows_key"] != key:
        _BARS.update(rows_key=key, rows=core.rows_with(bars, extra_rows, height - (core.TOP + core.BOTTOM) * s,
                                                       view.px_per_s, s))
    return _BARS["rows"]


def _extras(scene, a, bars) -> list:
    from . import film_extras
    return film_extras.bars(scene, a, bars)


def layout(region, scene, a, bars=None, rows=None, hold=None, extras=None):
    """(Layout, View, bars) of ``a``'s bars in a time line region. ``rows``: {step's row in the list: its row here} a
    drag began with (States). ``extras``: the bars that are no steps as a drag shows them (None: as they are)."""
    view = View(region, int(a.fps))
    s = scale()
    kept = bars is None
    bars = cached_bars(scene, a) if kept else bars
    if not is_states(scene):
        return core.lay_out(bars, view.x_of, region.height, s), view, bars
    if extras is None:
        extras = _extras(scene, a, bars) if hasattr(a, "cards") else []      # (no animation yet: a drag's stand-in)
    if kept:
        got = _rows(bars, view, region.height, s, max(core.rows_of(extras), default=-1) + 1) if bars else (None, 0)
        lay = core.lay_out_states(bars, view.x_of, region.height, s, got[0], _BARS["hold"], extras, got[1])
    else:
        rows = [rows[b.index] for b in bars] if rows is not None and all(b.index in rows for b in bars) else None
        lay = core.lay_out_states(bars, view.x_of, region.height, s, rows, hold, extras)
    return lay, view, bars


def hit_at(region, scene, x: float, y: float):
    """(animation, placed bar, part, layout, view, bars) under region point (x, y), or None."""
    a = anim_of(scene)
    if a is None or not is_on(scene) or not len(a.blocks):
        return None
    lay, view, bars = layout(region, scene, a)
    h = core.hit(lay, x, y)
    if h is None:
        return None
    return a, h[0], h[1], lay, view, bars


# ---------------------------------------------------------------------------
# drawing
# ---------------------------------------------------------------------------

def _shader():
    import gpu
    if _SHADER[0] is None:
        _SHADER[0] = gpu.shader.from_builtin("UNIFORM_COLOR")
    return _SHADER[0]


def _rects(rects, colour) -> None:
    if not rects:
        return
    from gpu_extras.batch import batch_for_shader
    pos, idx = [], []
    for x0, y0, x1, y1 in rects:
        n = len(pos)
        pos += [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        idx += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    sh = _shader()
    batch = batch_for_shader(sh, "TRIS", {"pos": pos}, indices=idx)
    sh.uniform_float("color", colour)
    batch.draw(sh)


_FLAT = [None]


def _boxes(boxes) -> None:
    """Every box of the bars in ONE batch, each with its own colour (in drawing order: a later box on top)."""
    _quads([(((x0, y0), (x1, y0), (x1, y1), (x0, y1)), c) for (x0, y0, x1, y1), c in boxes])


def _quads(quads) -> None:
    """Four-cornered shapes (boxes, keys) in ONE batch, each with its own colour, a later one on top."""
    if not quads:
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    if _FLAT[0] is None:
        _FLAT[0] = gpu.shader.from_builtin("FLAT_COLOR")
    pos, col, idx = [], [], []
    for corners, c in quads:
        n = len(pos)
        pos += corners
        col += [c, c, c, c]
        idx += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    batch_for_shader(_FLAT[0], "TRIS", {"pos": pos, "color": col}, indices=idx).draw(_FLAT[0])


def _lines(segs, colour) -> None:
    if not segs:
        return
    from gpu_extras.batch import batch_for_shader
    pos = [p for s in segs for p in s]
    sh = _shader()
    batch = batch_for_shader(sh, "LINES", {"pos": pos})
    sh.uniform_float("color", colour)
    batch.draw(sh)


_COLOURS = [0.0, None]


def colours():
    """(selected, other, lighter other, lighter selected) bar colours: the app colour for the selected step, a calm
    grey for the rest (no colour per kind, as the owner asked for the gear nodes). Worked out at most once a second
    (0.2 ms: a fifth of the drawing's budget)."""
    import time
    now = time.monotonic()
    if _COLOURS[1] is not None and now - _COLOURS[0] < 1.0:
        return _COLOURS[1]
    _COLOURS[:] = [now, _colours()]
    return _COLOURS[1]


def _colours():
    try:
        from ..core import colours as C
        from . import app_colour
        base = C.floats(C.shades(app_colour.app()).base)
    except Exception:  # noqa: BLE001 - while Blender starts or quits
        base = (0.24, 0.62, 0.35)
    sel = (*base[:3], 0.70)

    def lighter(c):
        return (*(min(1.0, v + 0.18) for v in c[:3]), c[3])
    return sel, GREY, lighter(GREY), lighter(sel)


def _text(x, y, text, size, clip=None, colour=(1.0, 1.0, 1.0, 0.95)) -> None:
    import blf
    blf.size(0, size)
    blf.color(0, *colour)
    if clip is not None:
        blf.enable(0, blf.CLIPPING)
        blf.clipping(0, *clip)
    blf.position(0, x, y, 0)
    blf.draw(0, text)
    if clip is not None:
        blf.disable(0, blf.CLIPPING)


def _draw() -> None:
    ctx = bpy.context
    area, region, scene = ctx.area, ctx.region, ctx.scene
    if not is_timeline(area) or scene is None:
        return
    from . import more_rows
    more_rows.drew(area)
    ghost = STATE["ghost"] if STATE["area"] == area.as_pointer() else None
    a = anim_of(scene)
    if ghost is None and (not is_on(scene) or a is None or not len(a.blocks)):
        return
    a = ghost.film if a is None else a
    if a is None:
        return
    try:
        if not is_on(scene):                               # (the bars are switched off: only where it would land)
            _draw_moment(region, scene, a, ghost)
        else:
            _draw_bars(area, region, scene, a)
    except Exception as exc:  # noqa: BLE001 - a drawing must never stop the time line
        print("Fresing Render: step bars:", exc)


def _draw_moment(region, scene, a, ghost) -> None:
    """Only the line at a ghost's moment and its words."""
    s = scale()
    _quads([_ghost_line(region, View(region, int(a.fps)), ghost, s, ink())])
    _ghost_words(region, View(region, int(a.fps)), ghost, s)


def _draw_bars(area, region, scene, a) -> None:
    import gpu
    ghost = STATE["ghost"] if STATE["area"] == area.as_pointer() else None
    if ghost is None:
        lay, view, bars = layout(region, scene, a)
    else:
        if ghost.hold is None and is_states(scene):         # (kept with the ghost: a redraw between two mouse moves)
            ghost.hold = core.holds(ghost.bars, max((b.end for b in ghost.bars), default=0.0))
        lay, view, bars = layout(region, scene, a, ghost.bars, ghost.rows, ghost.hold, ghost.extras)
    if lay.states:
        _draw_states(area, region, scene, a, lay, view, bars, ghost)
        return
    s = lay.scale
    w = region.width
    shown = [p for p in lay.placed if p.x1 >= 0 and p.x0 <= w]       # bars outside the visible frames: nothing to draw
    sel, grey, grey_l, sel_l = colours()
    inks = ink()
    mine = STATE["area"] == area.as_pointer()
    hover = STATE["hover"] if mine else None
    busy = STATE["busy"] if mine else None
    boxes = []
    for p in shown:
        b = p.bar
        c = (sel_l if b.with_above else sel) if b.selected else (grey_l if b.with_above else grey)
        if ghost is not None and b.index == ghost.index:
            c = (*sel[:3], GHOST_A)
        boxes.append(((p.x0, p.y0, p.x1, p.y1), c))
    gpu.state.blend_set("ALPHA")
    marks, ends, handles = [], [], []
    for p in shown:
        b = p.bar
        if b.index in (hover, busy):                       # an outline round the bar under the mouse / dragged
            x0, y0, x1, y1 = p.x0, p.y0, p.x1, p.y1
            marks += [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
            if not b.instant:
                ends.append((p.x1 - core.END_W * s, p.y0, p.x1, p.y1))
        if p.has_handle(s):                                # the scrub handle: a small light block at the left end
            hx = p.x0
            if busy == b.index and STATE["part"] == core.SCRUB and STATE["frame"] is not None:
                hx = min(max(view.x_frame0 + STATE["frame"] * view.px_per_frame - 2 * s, p.x0), p.x1 - 4 * s)
            handles.append((hx + 1 * s, p.y0 + 1 * s, hx + 4 * s, p.y1 - 1 * s))
    boxes += [(r, inks["handle"]) for r in handles] + [(r, inks["end"]) for r in ends]
    _boxes(boxes)
    _lines(marks, inks["outline"])
    gpu.state.blend_set("NONE")
    if lay.text:
        size = max(7.0, min(11.0, lay.row_h / s - 2.0)) * s
        names = []                                         # (all of them drawn at once: ``name_sheet``)
        for p in shown:
            if p.width < 14 * s:
                continue
            left = p.x0 + (6 if p.has_handle(s) else 2) * s
            sign = KIND_SIGN.get(p.bar.kind, "")
            names.append((f"{sign} {p.bar.label}" if sign else p.bar.label, max(left, 2 * s) if p.x0 < 0 else left,
                          p.y0 + (lay.row_h - size * 0.75) / 2, max(p.x0, 0.0), min(p.x1 - 2 * s, w), p.y0, p.y1))
        name_sheet.draw(names, size, inks["name"])
    _under_and_beside(region, lay, view, bars, scene, a, s, inks, busy if busy is not None else hover, ghost)


def _under_and_beside(region, lay, view, bars, scene, a, s, inks, show, ghost) -> None:
    """What both ways of drawing end with: the hint that rows are left out, the ghost's line, the words at the mouse."""
    if (lay.hidden or lay.unseen) and (ghost is None or ghost.film is None):      # (a drag from the list says it itself)
        from . import more_rows
        more = more_rows.offers()
        msg = (HINT_MORE if more else HINT).format(n=len(bars)) if lay.hidden else HINT_EXTRAS_MORE if more else HINT_EXTRAS
        _text(region.width - 340 * s, 6 * s, msg, 10 * s, colour=inks["hint"])
    if ghost is not None:
        if not lay.states:
            _quads([_ghost_line(region, view, ghost, s, inks)])
        _ghost_words(region, view, ghost, s)
    elif show is not None:
        _tip(region, lay, show, scene, a, s)


_TRACKS = [0.0, None]


def track_colours() -> tuple:
    """({"motion" / "camera" / "apart" / "rest": rgb}, the selected key's rgb) on the theme in use; asked at most once
    a second, as ``colours``."""
    import time
    now = time.monotonic()
    if _TRACKS[1] is None or now - _TRACKS[0] >= 1.0:
        try:
            from . import ui_colours
            g = ui_colours.ground()
        except Exception:  # noqa: BLE001 - no theme: the dark ones
            g = U.DARK
        try:
            from ..core import colours as C
            from . import app_colour
            app = C.floats(U.shades(app_colour.app(), g).line)
        except Exception:  # noqa: BLE001 - while Blender starts or quits
            app = (0.45, 0.80, 0.52)
        _TRACKS[:] = [now, (U.pick(g, TRACK_DARK, TRACK_LIGHT), tuple(app[:3]))]
    return _TRACKS[1]


def _diamond(x: float, y: float, r: float):
    return ((x, y - r), (x + r, y), (x, y + r), (x - r, y))


_WIDTHS: dict = {}


def _wide(text: str, size: float) -> float:
    """A name's width in px (blf asked once per name and size)."""
    import blf
    got = _WIDTHS.get((text, size))
    if got is None:
        if len(_WIDTHS) > 2000:
            _WIDTHS.clear()
        blf.size(0, size)
        got = _WIDTHS[(text, size)] = blf.dimensions(0, text)[0]
    return got


def name_place(p, wide: float, r: float, s: float, w: float) -> tuple | None:
    """(x of a name, the left and right it is cut off at) for one step as States, None = no room: a state's name stands
    before its key, in the move that leads to it; when it does not fit there, after it over the hold; else in the
    wider of the two."""
    pad = 2 * s
    grip = core.handle(p, s)
    left = max(p.x0 + pad if grip is None else grip + 6 * s, pad)
    if p.key is None:
        lo, hi = left, min(p.x1 - pad, w) if not p.bar.instant else min(p.x1 + pad + wide, w)
        if p.bar.instant:
            lo = p.x1 + pad
        return (lo, lo, hi) if hi - lo >= 10 * s else None
    before = (left, min(p.key - r - pad, w - pad))
    after = (max(p.key + r + pad, pad), min((p.hold if p.hold is not None else p.key) - pad, w - pad))
    if not p.bar.instant and before[1] - before[0] >= wide:
        return before[1] - wide, before[0], before[1]
    if after[1] - after[0] >= wide:
        return after[0], *after
    lo, hi = after if p.bar.instant or after[1] - after[0] > before[1] - before[0] else before
    return (lo, lo, hi) if hi - lo >= 14 * s else None


def _draw_states(area, region, scene, a, lay, view, bars, ghost) -> None:
    """The steps as what is reached: a hold's line, the move as a bar, the key at its end, its name."""
    import gpu
    s, w = lay.scale, region.width
    tracks, app = track_colours()
    inks = ink()
    mine = STATE["area"] == area.as_pointer()
    hover = STATE["hover"] if mine else None
    busy = STATE["busy"] if mine else None
    lit = busy if busy is not None else hover
    r = min(core.KEY_R * s, lay.row_h / 2)
    shown = [p for p in lay.placed if (p.hold or p.x1) >= -r and p.x0 <= w + r]
    lines, moves, keys = [], [], []
    for p in shown:
        b, y = p.bar, (p.y0 + p.y1) / 2
        c = tracks[TRACK_OF.get(core.head(b), "rest")]
        g = ghost is not None and b.index == ghost.index
        if p.hold is not None:
            lines.append(((max(p.key, 0.0), y - 0.75 * s, min(p.hold, w), y + 0.75 * s), (*c, HOLD_A)))
        if b.instant and p.key is None:                    # a mark: a tick over the row
            moves.append(((p.x0, p.y0, p.x1, p.y1), (*(app if b.selected else inks["name"][:3]), 0.95)))
        elif not b.instant:
            moves.append(((p.x0, p.y0, p.x1, p.y1), (*c, GHOST_A if g else MOVE_A if p.key is not None else PLAY_A)))
            grip = core.handle(p, s)
            if grip is not None and not g:
                if busy == b.index and STATE["part"] == core.SCRUB and STATE["frame"] is not None:
                    grip = min(max(view.x_frame0 + STATE["frame"] * view.px_per_frame - 2 * s, p.x0), p.x1 - 4 * s)
                moves.append(((grip + s, p.y0 + s, grip + 4 * s, p.y1 - s), inks["handle"]))
            if lit == b.index:                             # what can be taken hold of: its left / right end
                x0, x1 = (p.x0, p.x0 + 2 * s) if p.key is not None else (p.x1 - 3 * s, p.x1)
                moves.append(((x0, p.y0, x1, p.y1), inks["outline"]))
        if p.key is not None:
            big = r + (1.0 * s if lit == b.index or g else 0.0)
            keys.append((_diamond(p.key, y, big + 1.2 * s), KEY_EDGE))
            keys.append((_diamond(p.key, y, big), (*app, 1.0) if b.selected or g else KEY_INK))
    extras = [p for p in lay.extras if p.x1 >= 0 and p.x0 <= w]
    for p in extras:                                       # what is no step: a bar; its ends that can be taken hold of
        c = tracks[EXTRA_TRACK.get(p.bar.kind, "rest")]
        g = ghost is not None and p.bar.index == ghost.index
        moves.append(((p.x0, p.y0, p.x1, p.y1), (*c, GHOST_A if g else MOVE_A)))
        if lit == p.bar.index:
            moves += [((x0, p.y0, x1, p.y1), inks["outline"]) for grip, x0, x1 in (
                (core.START, p.x0, p.x0 + 2 * s), (core.END, p.x1 - 3 * s, p.x1)) if grip in p.bar.grips]
    gpu.state.blend_set("ALPHA")
    if ghost is not None:
        keys.append(_ghost_line(region, view, ghost, s, inks))
    _quads([(((x0, y0), (x1, y0), (x1, y1), (x0, y1)), c) for (x0, y0, x1, y1), c in lines + moves] + keys)
    marks = []
    for p in shown:                                        # the selected step's bar, or what plays under the mouse
        if (p.bar.selected or p.bar.index == lit) and not p.bar.instant and p.key is None:
            marks += [((p.x0, p.y0), (p.x1, p.y0)), ((p.x1, p.y0), (p.x1, p.y1)), ((p.x1, p.y1), (p.x0, p.y1)),
                      ((p.x0, p.y1), (p.x0, p.y0))]
    _lines(marks, (*app, 1.0) if lit is None else inks["outline"])
    gpu.state.blend_set("NONE")
    if lay.text:
        size = max(7.0, min(11.0, lay.row_h / s - 2.0)) * s
        names = []
        for p in [*shown, *extras]:
            text = p.bar.label
            if p.key is None and not p.bar.instant:
                text = f"{KIND_SIGN[p.bar.kind]} {text}" if p.bar.kind in KIND_SIGN else text
            at = name_place(p, _wide(text, size), r, s, w)
            if at is not None:
                names.append((text, at[0], p.y0 + (lay.row_h - size * 0.75) / 2, at[1], at[2] + 1, p.y0, p.y1))
        name_sheet.draw(names, size, inks["name"])
    _under_and_beside(region, lay, view, bars, scene, a, s, inks, lit, ghost)


# -- the ghost of a drag -----------------------------------------------------

class Ghost:
    """What a drag would do if it ended here. ``bars``: every step as it would then be; ``index``: the one that is
    dragged (``core.key_states.NEW`` = -1 for a thing that is not there yet); ``at``: the moment of the line (s);
    ``words``; ``ok`` False = it is refused (the bars are as they are); ``rows``: the rows the drag began with."""

    def __init__(self, bars, index, at: float, words: str, ok: bool = True, rows: dict | None = None):
        self.bars, self.index, self.at, self.words, self.ok, self.rows = bars, index, at, words, ok, rows
        self.extras = None                                 # the bars that are no steps, when one of them is dragged
        self.film = None                                   # a drag from the list: what stands in for an animation, if none is there
        self.hold = None                                   # ``core.holds`` of its bars, worked out when it is drawn


def ghost_step(bars, result, index: int, want: float, rows: dict | None = None, note: str = "") -> Ghost:
    """The ghost of a step that is there, dragged to ``want`` (s). ``result``: ``key_states.preview_move``'s."""
    b = next(x for x in bars if x.index == index)
    if not result.ok:
        return Ghost(bars, index, want, result.refused, False, rows)
    now = core.previewed(bars, result, index=index)
    at = result.end if b.is_key else result.start
    words = " · ".join([core.key_words(b.label, b.role, result.start, result.end, b.instant),
                        *([note] if note else []), *result.said[:1]])
    return Ghost(now, index, at, words, True, rows)


def ghost_new(scene, a, thing, result, want: float, rows: dict | None = None, bars=None,
              moves: bool = False) -> Ghost:
    """The ghost of a thing that is not on the time line yet, held over ``want`` (s). ``result``:
    ``key_states.preview``'s for it. ``moves``: its bar has the step's own name, as in Moves. (0856d; Ctrl + drag of a key uses it too.)"""
    from . import key_states, steps
    bars = cached_bars(scene, a) if bars is None else bars
    if not result.ok:
        return Ghost(bars, -1, want, result.refused, False, rows)
    k, b = steps.get(thing.kind), key_states._New(thing)
    b.id_data = scene                                       # (a weather's name asks where the project's place is)
    if thing.kind == "WEATHER" and "wx_hour" not in thing.settings:
        from . import weather
        weather.step_from_preset(scene, b, b.wx_preset)     # what choosing the preset does to a step that is there
    step = k.label_of(b) if k.label_of is not None else k.label
    label = state_name(b, step)
    new = core.Bar(index=-1, start=result.start, duration=max(0.0, result.end - result.start),
                   label=(b.name or step) if moves else label,
                   kind=thing.kind, instant=result.end - result.start < 1e-6, role=result.role, track=result.track)
    old = next((state_name(a.blocks[x.index], x.label) for x in bars if result.replaced and x.index == result.index), "")
    now = core.previewed(bars, result, new=new)
    words = " · ".join([core.key_words(label, result.role, result.start, result.end, new.instant),
                        *([f"instead of {old}"] if old else []), *result.said[:1]])
    index = result.index if result.replaced else -1
    if rows is not None and -1 not in rows:                 # its row: the one of its track's others, else a free one
        near = [rows[x.index] for x in bars if x.track == result.track and x.track and x.index in rows]
        rows = {**rows, -1: near[-1] if near else max(rows.values(), default=-1) + 1}
    return Ghost(now, index, result.end if result.role == steps.STATE else result.start, words, True, rows)


def drag_bars(scene, a) -> list:
    """The steps as a drag from the list needs them (roles and tracks), named as they are drawn now (task 0856d)."""
    out = state_bars(scene, a)
    if is_states(scene):
        return out
    now = {b.index: b for b in bars_of(scene, a)}
    return [dataclasses.replace(b, label=now[b.index].label, with_above=now[b.index].with_above) if b.index in now else b
            for b in out]


def rows_now(region, scene, a) -> dict:
    """{step's row in the list: its row on the time line} as drawn now: a drag keeps them, so nothing jumps under it."""
    if not is_states(scene):
        return {}
    lay, view, bars = layout(region, scene, a)
    if not bars:
        return {}
    more = max(core.rows_of(_extras(scene, a, bars)), default=-1) + 1
    return {b.index: r for b, r in zip(bars, _rows(bars, view, region.height, scale(), more)[0])}


def show_ghost(area, ghost: Ghost | None, mouse: tuple | None = None) -> None:
    """Draws ``ghost`` on this time line until ``hide_ghost`` (``mouse``: region px, for the words beside it)."""
    STATE.update(ghost=ghost, area=area.as_pointer())
    if mouse is not None:
        STATE["mouse"] = mouse
    area.tag_redraw()


def hide_ghost() -> None:
    STATE["ghost"] = None
    redraw_timelines()


def _ghost_line(region, view, ghost, s, inks) -> tuple:
    """The line at the ghost's moment, as one of ``_quads``."""
    x, y0, y1 = view.x_of(ghost.at), 4 * s, region.height - core.TOP * s
    return ((x - 0.75 * s, y0), (x + 0.75 * s, y0), (x + 0.75 * s, y1), (x - 0.75 * s, y1)), \
        inks["outline"] if ghost.ok else NO_INK


def _ghost_words(region, view, ghost, s) -> None:
    mouse = STATE["mouse"] or (view.x_of(ghost.at), region.height / 2)
    _words(region, mouse[0], region.height - core.TOP * s - 15 * s if mouse[1] < region.height / 2 else 6 * s,
           ghost.words, s)


def _words(region, mx: float, y: float, text: str, s: float) -> None:
    """A line of words beside the mouse on a dark box: right of it, near the right side left of it."""
    import blf
    size = 11 * s
    blf.size(0, size)
    w, h = blf.dimensions(0, text)
    x = mx + 12 * s
    if x + w + 8 * s > region.width:
        x = mx - 12 * s - w
    x = max(min(x, region.width - w - 8 * s), 6 * s)
    low = 14 * s if region.height >= h + 20 * s else 4 * s  # (over the scroll bar, which is drawn on top)
    y = max(min(y, region.height - h - 6 * s), low)        # (at 200 % text size the time line is lower than that place)
    import gpu
    gpu.state.blend_set("ALPHA")
    _rects([(x - 4 * s, y - 3 * s, x + w + 4 * s, y + h + 4 * s)], (0.08, 0.08, 0.08, 0.92))
    gpu.state.blend_set("NONE")
    _text(x, y, text, size)


def _extra_words(a, bar) -> str:
    from . import film_extras
    return film_extras.words(a, bar)


def _tip(region, lay, index, scene, a, s) -> None:
    """The hover line (name, start, duration) beside the mouse, on a dark box."""
    from . import animation
    p = next((p for p in (*lay.placed, *lay.extras) if p.bar.index == index), None)
    if p is None:
        return
    b = a.blocks[index] if 0 <= index < len(a.blocks) else None
    text = STATE["said"]
    if not text and lay.states:
        q = p.bar
        text = " · ".join(x for x in (
            _extra_words(a, q) if q.index <= core.EXTRA else
            core.key_words(q.label, q.role, q.start, q.end, q.instant) if q.role else core.tip(q),
            animation.time_problem(a, b) if b is not None else "", STATE["why"]) if x)
    text = text or core.tip(p.bar, animation.time_problem(a, b) if b is not None else "")
    if lay.states:
        _words(region, (STATE["mouse"] or (p.x0, p.y1))[0], min(p.y1 + 4 * s, region.height - 26 * s - 11 * s), text, s)
        return
    import blf
    size = 11 * s
    blf.size(0, size)
    w, h = blf.dimensions(0, text)
    mx = (STATE["mouse"] or (p.x0, p.y1))[0]
    x = min(max(mx + 12 * s, 4 * s), region.width - w - 12 * s)
    y = min(p.y1 + 4 * s, region.height - h - 26 * s)
    import gpu
    gpu.state.blend_set("ALPHA")
    _rects([(x - 4 * s, y - 3 * s, x + w + 4 * s, y + h + 4 * s)], (0.08, 0.08, 0.08, 0.92))
    gpu.state.blend_set("NONE")
    _text(x, y, text, size)


def redraw_timelines() -> None:
    wm = bpy.context.window_manager
    if wm is None:
        return
    for win in wm.windows:
        for ar in win.screen.areas:
            if is_timeline(ar):
                ar.tag_redraw()


def toggled(_self=None, _context=None) -> None:
    """The setting "Steps on the time line" changed: the time lines draw again."""
    redraw_timelines()


# ---------------------------------------------------------------------------
# scrub one step (pick E)
# ---------------------------------------------------------------------------

class Scrub:
    """The frame inside one step, under the mouse. ``mode``: "motion" (only this step moves; the rest stays at the
    step's start), or "frame" (the plain frame inside the step: not built, or built before the steps changed)."""

    def __init__(self, scene, a, index: int):
        from . import animation, joints, steps
        from ..core import hand_keys as HK
        self.scene = scene
        b = a.blocks[index]
        t = animation.step_times_of(a)[index]
        self.first = animation.frame_of(a, t.start)
        self.last = max(self.first, animation.frame_of(a, t.start + t.duration))
        self.was = scene.frame_current
        self.holds = []                                   # (joint name, value at the step's start)
        self.camera = None                                # (camera, its matrix at the step's start)
        self.mode = "frame"
        built = scene.fresing.anim_baked == a.name and not animation.is_stale(scene)
        if not built:
            return
        sid = animation._step_id(b)
        wins = (animation._json_of(scene, HK.STEP_WINDOWS).get(a.name) or {})
        mine = {uid for uid, w in wins.items() if any(x[0] == sid for x in w)}
        if not sid or not mine and not steps.camera_mode(b):
            return                                       # this step moves no joint Build recorded: the plain frame
        by_uid = {uid: j for uid, j in animation._joint_ids(scene).values()}
        scene.frame_set(self.first)
        for uid in wins:
            if uid in mine:
                continue
            j = by_uid.get(uid)
            if j is None or j.motion is None:
                continue
            self.holds.append((j.name, joints.get_value(j)))
        if not steps.camera_mode(b):
            cam = bpy.data.objects.get(animation.ANIM_CAMERA)
            if cam is not None and cam.animation_data is not None and cam.animation_data.action is not None:
                self.camera = (cam.name, cam.matrix_world.copy())
        self.mode = "motion"
        self._mute(animation, joints)

    def _mute(self, animation, joints) -> None:
        """The held joints' and the camera's keys are muted while the scrub lasts: the app's window works the frame
        out once more after each mouse move, and the keys would put them back where the frame has them."""
        self.muted = []                                   # (F-curve, was it muted)

        def add(fc):
            if fc is not None:
                self.muted.append((fc, fc.mute))
                fc.mute = True
        for name, _v in self.holds:
            j = joints.find(self.scene, name)
            bag = animation._bag(j.motion) if j is not None and j.motion is not None else None
            if bag is not None:
                add(bag.fcurves.find(f'["{joints.VALUE}"]', index=0))
        if self.camera is not None:
            bag = animation._bag(bpy.data.objects[self.camera[0]])
            for fc in bag.fcurves if bag is not None else ():
                add(fc)

    def _unmute(self) -> None:
        for fc, was in getattr(self, "muted", ()):
            try:
                fc.mute = was
            except ReferenceError:                       # the action went (undo): nothing to put back
                pass
        self.muted = []

    def request(self, frame: int) -> None:
        """A mouse move. The held curves are already muted at the first pose. Like Blender's playhead,
        ask for the last frame at redraw instead of evaluating every pixel crossed before it."""
        frame = min(max(int(frame), self.first), self.last)
        if self.scene.frame_current != frame:
            self.scene.frame_current = frame

    def show(self, frame: int) -> None:
        from . import joints
        frame = min(max(int(frame), self.first), self.last)
        sc = self.scene
        if self.mode == "frame":
            sc.frame_current = frame                      # Blender's own way: worked out at the next redraw
            return
        sc.frame_set(frame)
        for name, v in self.holds:
            j = joints.find(sc, name)
            if j is not None and j.motion is not None:
                j.motion[joints.VALUE] = float(v)        # what the step's start had; the next frame change puts it back
                joints.tag_moved(j.motion)
        if self.camera is not None:
            cam = bpy.data.objects.get(self.camera[0])
            if cam is not None:
                cam.matrix_world = self.camera[1]

    def end(self, keep: bool = True) -> None:
        """Released: the whole animation at the frame the scrub stopped on (or back where it was: Esc)."""
        sc = self.scene
        f = sc.frame_current if keep else self.was
        self._unmute()
        sc.frame_set(f)                            # even if the last request has not been drawn yet


# ---------------------------------------------------------------------------

@bpy.app.handlers.persistent
def new_project(_filepath=None, *_args) -> int:
    """Task 0856c: a new project's steps are drawn as States; one that was saved before, and what the app makes in the
    background, keeps its own (an older project has no such setting: Moves). As ``sea_settings.new_project``. Returns
    how many scenes it set."""
    if bpy.data.filepath or _in_background():
        return 0
    n = 0
    for sc in bpy.data.scenes:
        s = getattr(sc, "fresing", None)
        if s is None or sc.library is not None or sc.get("fr_format") is not None or s.is_property_set("bars_view"):
            continue
        s.bars_view = core.STATES
        n += 1
    return n


def _in_background() -> bool:      # (a test sets the app's window case with monkeypatch)
    return bool(bpy.app.background)


def _after_start() -> None:
    new_project()


def _header(self, context) -> None:
    """Moves | States in the time line's header (task 0856c), beside Blender's own."""
    scene = context.scene
    if not is_timeline(context.area) or not is_on(scene):
        return
    a = anim_of(scene)
    if a is None or not len(a.blocks) or not can_edit(context):
        return
    self.layout.separator()
    self.layout.row(align=True).prop(scene.fresing, "bars_view", expand=True)


def can_edit(context) -> bool:
    """Not in the Client view (its lock refuses the drag's operator)."""
    try:
        return bool(bpy.ops.fresing.anim_bar_remove.poll())
    except (AttributeError, RuntimeError):
        return False


def forget(*_args) -> None:
    """Nothing is hovered, dragged or drawn on top any more (another project, an undo)."""
    STATE.update(hover=None, busy=None, part=None, mouse=None, area=0, frame=None, said="", ghost=None, why="")
    _BARS.update(key=None, bars=None, rows_key=None)


def register() -> None:
    if _DRAW[0] is None:
        _DRAW[0] = bpy.types.SpaceDopeSheetEditor.draw_handler_add(_draw, (), "WINDOW", "POST_PIXEL")
        bpy.types.DOPESHEET_HT_header.append(_header)
        bpy.app.handlers.load_post.append(new_project)
        if not bpy.app.background:         # (the app's first start enables the extension inside load_post)
            bpy.app.timers.register(_after_start, first_interval=0.2)
        from . import more_rows
        more_rows.start()


def unregister() -> None:
    if _DRAW[0] is not None:
        bpy.types.SpaceDopeSheetEditor.draw_handler_remove(_DRAW[0], "WINDOW")
        _DRAW[0] = None
        bpy.types.DOPESHEET_HT_header.remove(_header)
        if new_project in bpy.app.handlers.load_post:
            bpy.app.handlers.load_post.remove(new_project)
        from . import more_rows
        more_rows.stop()
    _SHADER[0] = None
    name_sheet.free()
    forget()
