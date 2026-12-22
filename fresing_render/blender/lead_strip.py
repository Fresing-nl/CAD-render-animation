"""The edit window's strip of bars (task 0572c) – the drawing, and the strip's own area in the window.

The edit window (Edit lead motions…, a function window – ``form_window``, mark ``fresing.lead_edit``) gets a second
area at its bottom: an empty **Text editor** (no text, no header, no side bar) whose ``WINDOW`` region is our canvas –
it draws nothing heavy of its own (a 3D view would draw the scene at every hover; an Image editor's active tool takes
the left mouse before an add-on's keymap), and ``ops_lead_strip``'s press sits first in its "Text" keymap. The page
above keeps scrolling; the strip stays where it is.

The drawing reads the selected lead motion's rows only (``bars_of``) – never the scene's objects – cached on a key of
the rows' own numbers; the words of a child row's problem (``row_problem`` builds every lead motion's core form) are
read only when the key changes.

``redraw`` is called by ``lead_motions.apply`` (a row or a slider changed anywhere: the page, the drop-down, ▶) and by
the page's draw when the rows it shows differ from what the strip drew last. ``REC`` / ``note`` = Record bars:
``lead_motions.position_changed`` notes every slider moved by hand while it runs.
"""

from __future__ import annotations

import dataclasses
import time

import bpy

from .areas import set_regions
from ..core import lead_motions as core
from ..core import lead_strip as S
from ..core import ui_colours as U
from . import lead_motions

IDNAME = "fresing.lead_edit"
STRIP_TYPE = "TEXT_EDITOR"
STRIP_PX = 230                        # the strip's height at UI scale 1 (ruler + 8 lanes + the hint line)
HINT = "Drag a bar to move it, its ends to change when it starts and ends (Shift: snap). Drag the ruler to try it."
STATE = {"hover": None, "part": None, "busy": None, "said": "", "mouse": None, "warn": None, "warn_key": None,
         "draw_ms": [], "split": 0, "watch": None, "refused": "", "drawn_key": None}
_CACHE = {"key": None, "bars": None}
# Record bars: the composite's name, its start, (s, lead motion, %), each slider's place at Start
REC = {"on": "", "t0": 0.0, "events": [], "at": {}}


def note(lm) -> None:
    """A slider moved by hand while Record bars runs (``lead_motions.position_changed`` calls it). The first move of a
    slider also notes where it stood at Start, so a click (the slider jumps) is a stroke too."""
    if not REC["on"] or lm.name == REC["on"]:
        return
    t = time.monotonic() - REC["t0"]
    if not any(e[1] == lm.name for e in REC["events"]) and lm.name in REC["at"]:
        REC["events"].append((t, lm.name, float(REC["at"][lm.name])))
    REC["events"].append((t, lm.name, float(lm.position)))


def record_start(scene, lm) -> None:
    REC.update(on=lm.name, t0=time.monotonic(), events=[],
               at={m.name: float(m.position) for m in scene.fresing.lead_motions})


def record_stop() -> tuple[list, float]:
    """(events, seconds) of the recording, and Record off."""
    events, secs = list(REC["events"]), time.monotonic() - REC["t0"]
    REC.update(on="", events=[], at={})
    return events, secs


def recording() -> str:
    return REC["on"]


_DRAW = [None]


def window():
    from . import form_window
    w = form_window.windows(IDNAME)
    return w[0] if w else None


def is_strip(context) -> bool:
    area = getattr(context, "area", None)
    if area is None or area.type != STRIP_TYPE:
        return False
    from . import form_window
    return form_window.key_of(getattr(context, "window", None)) == IDNAME


def strip_area(win):
    return next((a for a in win.screen.areas if a.type == STRIP_TYPE), None) if win is not None else None


def scale() -> float:
    return bpy.context.preferences.system.ui_scale or 1.0


# ---------------------------------------------------------------------------
# the bars
# ---------------------------------------------------------------------------

def _key(scene, lm):
    rows = tuple((r.kind, r.child, r.joint, round(r.start, 4), round(r.end, 4), round(r.child_from, 4),
                  round(r.child_to, 4), round(r.v0, 6), round(r.v1, 6)) for r in lm.rows)
    # the other lead motions' names: a bar's lead motion renamed into place is no longer "not there"
    return (lm.name, rows, lm.rows_index, tuple(m.name for m in scene.fresing.lead_motions),
            len(scene.fresing.joints))


def bars_of(scene, lm) -> list:
    key = _key(scene, lm)
    if _CACHE["key"] == key:
        return _CACHE["bars"]
    out = []
    for i, r in enumerate(lm.rows):
        if lead_motions.is_child(r):
            text = S.bar_text(r.child or "?", r.child_from, r.child_to)
        else:
            text = S.bar_text(r.joint or "?", r.v0, r.v1, lambda v, j=r.joint: lead_motions.unit_text(scene, j, v))
        out.append(S.Bar(i, float(r.start), float(r.end), text, lead_motions.is_child(r),
                         lead_motions.row_problem(scene, r, lm), i == lm.rows_index))
    _CACHE.update(key=key, bars=out)
    return out


def layout_of(region, scene, lm):
    return S.layout(bars_of(scene, lm), region.width, region.height, scale(), [st.at for st in lm.stops])


def shown_key(scene, lm):
    """What the strip shows of the rows (the page compares it with the last drawing: ``redraw`` when it differs)."""
    return _key(scene, lm) if lm is not None else None


def _warn_key(scene, lm):
    return (_key(scene, lm)[:2], tuple((m.name, m.seconds, tuple((r.kind, r.child, r.joint, round(r.start, 4),
                                                                  round(r.end, 4), round(r.child_from, 4),
                                                                  round(r.child_to, 4), round(r.v0, 6), round(r.v1, 6))
                                                                 for r in m.rows))
                                       for m in scene.fresing.lead_motions if m.name != lm.name))


def warnings(scene, lm) -> list:
    """The warning line's sentences (0572a's words), worked out only when the rows changed (≈ 14 ms) – the other lead
    motions' rows count too (a child's own rows). A change of the rows also clears a refusal said on the line."""
    key = _warn_key(scene, lm)
    if STATE["warn_key"] != key:
        c, lib = lead_motions.to_core(lm), lead_motions.all_core(scene)
        STATE["warn"] = core.warnings(c, lib, unit_of=lambda j, v: lead_motions.unit_text(scene, j, v))
        ov = core.overlaps(c, lib)
        STATE["after"] = (int(ov[0].a), int(ov[0].b)) if ov and STATE["warn"] and STATE["warn"][0] == ov[0].text \
            else ()
        if STATE["warn_key"] is not None and STATE["warn_key"][0][0] == key[0][0]:
            STATE["refused"] = ""
        STATE["warn_key"] = key
    return STATE["warn"]


def say(lm, text: str) -> None:
    """A refusal said on ``lm``'s warning line (only that lead motion's line says it)."""
    STATE["refused"], STATE["refused_lm"] = text, (lm.name if lm is not None and text else "")


def refusal(lm) -> str:
    """What is said on ``lm``'s warning line instead of its warnings ("" = nothing)."""
    text = STATE.get("refused") or ""
    return text if text and lm is not None and STATE.get("refused_lm") == lm.name else ""


def put_after_pair(scene, lm) -> tuple:
    """(row a, row b) for the warning line's Put it after – when its first warning is an overlap – else ()."""
    warnings(scene, lm)
    return STATE.get("after", ())


# ---------------------------------------------------------------------------
# drawing
# ---------------------------------------------------------------------------

_SH = [None, None]


def _boxes(boxes) -> None:
    if not boxes:
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    if _SH[0] is None:
        _SH[0] = gpu.shader.from_builtin("FLAT_COLOR")
    pos, col, idx = [], [], []
    for (x0, y0, x1, y1), c in boxes:
        n = len(pos)
        pos += [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        col += [c] * 4
        idx += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    batch_for_shader(_SH[0], "TRIS", {"pos": pos, "color": col}, indices=idx).draw(_SH[0])


def _lines(segs, colour) -> None:
    if not segs:
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    if _SH[1] is None:
        _SH[1] = gpu.shader.from_builtin("UNIFORM_COLOR")
    batch = batch_for_shader(_SH[1], "LINES", {"pos": [p for s in segs for p in s]})
    _SH[1].uniform_float("color", colour)
    batch.draw(_SH[1])


def _text(x, y, text, size, colour=(0.92, 0.92, 0.92, 1.0), clip=None) -> None:
    import blf
    blf.size(0, size)
    blf.color(0, *colour)
    if clip:
        blf.enable(0, blf.CLIPPING)
        blf.clipping(0, *clip)
    blf.position(0, x, y, 0)
    blf.draw(0, text)
    if clip:
        blf.disable(0, blf.CLIPPING)


# Drawn straight on the strip's ground (task 0549a's rule: a drawing asks ui_colours): today's values on a dark
# theme; on a light one the ground's own readable ink. Bars keep their greys – their names are drawn on the bar.
INK_TEXT = (0.80, 0.80, 0.80, 1.0)       # the hint line, the empty-strip messages
INK_SCALE = (0.75, 0.75, 0.75, 1.0)      # the ruler's "25 %"
INK_OUTLINE = (1.0, 1.0, 1.0, 0.35)      # the hovered bar's outline, the ruler's quarter lines
PAUSE = (1.0, 1.0, 1.0, 0.05)            # where nothing moves


def ink() -> dict:
    """The colours drawn on the strip's ground – the Text editor's back from the theme, asked once per draw."""
    try:
        from . import ui_colours
        from ..core import colours as C
        g = ui_colours.ground()
        try:
            back = C.hexc(C.rgb(tuple(bpy.context.preferences.themes[0].text_editor.space.back)[:3]))
            g = dataclasses.replace(g, timeline=back)
        except Exception:  # noqa: BLE001 - no theme field: the time line's ground is near enough
            pass
    except Exception:  # noqa: BLE001 - no theme (a background run): today's values
        g = U.DARK
    out = {k: U.on_ground_text(g, v, "timeline") for k, v in
           (("text", INK_TEXT), ("scale", INK_SCALE), ("outline", INK_OUTLINE))}
    out["pause"] = PAUSE if out["text"] == INK_TEXT else (0.0, 0.0, 0.0, PAUSE[3])
    return out


def _app_colour():
    try:
        from ..core import colours as C
        from . import app_colour
        return C.floats(C.shades(app_colour.app()).base)[:3]
    except Exception:  # noqa: BLE001
        return 0.24, 0.62, 0.35


def _draw() -> None:
    ctx = bpy.context
    if not is_strip(ctx):
        return
    t0 = time.perf_counter()
    try:
        _draw_strip(ctx.region, ctx.scene)
        STATE["error"] = ""
    except Exception as exc:  # noqa: BLE001 - a drawing never stops the window
        if STATE.get("error") != str(exc):               # (task 0786: once, not at every draw)
            print("Fresing Render: lead strip:", exc)
        STATE["error"] = str(exc)
    ms = STATE["draw_ms"]
    ms.append((time.perf_counter() - t0) * 1000.0)
    del ms[:-50]
    probe = STATE.get("probe")                       # tests: the colour drawn at a point of the region
    if probe:
        try:
            import gpu
            fb = gpu.state.active_framebuffer_get()
            vp = gpu.state.viewport_get()                # (the region's place in the window's framebuffer)
            px = fb.read_color(vp[0] + int(probe[0]), vp[1] + int(probe[1]), 1, 1, 4, 0, "FLOAT")
            px.dimensions = 4
            STATE["probed"] = tuple(float(v) for v in px)
        except Exception as exc:  # noqa: BLE001
            STATE["probed"] = str(exc)


def _draw_strip(region, scene) -> None:
    import gpu
    sc = scale()
    lm = lead_motions.active(scene)
    gpu.state.blend_set("ALPHA")
    k = ink()
    if lm is None:
        STATE["drawn_key"] = None
        _text(S.PAD_X * sc, region.height / 2, "Pick or make a lead motion above: its bars show here.", 13 * sc,
              k["text"])
        return
    STATE["drawn_key"] = _key(scene, lm)
    if not len(lm.rows):
        _text(S.PAD_X * sc, region.height / 2, "No rows yet: + by the Rows list adds a joint, Add a lead motion – each "
                                               "row is a bar here.", 13 * sc, k["text"])
        return
    lay = layout_of(region, scene, lm)
    base = _app_colour()
    boxes, lines = [], []
    r0, r1 = lay.ruler
    boxes.append(((0, r0, region.width, r1), (0.0, 0.0, 0.0, 0.25)))           # the ruler's band
    for a, b in core.pauses(lead_motions.to_core(lm)):                         # where nothing moves
        boxes.append(((lay.x_of(a), S.HINT_H * sc, lay.x_of(b), r0), (1.0, 1.0, 1.0, 0.05)))
    for q in (0, 25, 50, 75, 100):
        x = lay.x_of(q)
        lines.append(((x, S.HINT_H * sc), (x, r0)))
    busy = STATE["busy"]
    for p in lay.placed:
        b = p.bar
        if b.bad:
            c = (0.80, 0.25, 0.22, 0.85)
        elif b.selected or b.index == busy:
            c = (*base, 0.90)
        else:
            c = (0.50, 0.50, 0.50, 0.75) if b.child else (0.40, 0.40, 0.40, 0.75)
        boxes.append(((p.x0, p.y0, p.x1, p.y1), c))
        e = S.END_PX * sc
        if p.x1 - p.x0 >= 3 * e:                                               # the end handles, a shade darker
            d = (c[0] * 0.7, c[1] * 0.7, c[2] * 0.7, c[3])
            boxes.append(((p.x0, p.y0, p.x0 + e, p.y1), d))
            boxes.append(((p.x1 - e, p.y0, p.x1, p.y1), d))
    hv = STATE["hover"]
    for p in lay.placed:
        if p.bar.index == hv:
            lines += [((p.x0, p.y0), (p.x1, p.y0)), ((p.x1, p.y0), (p.x1, p.y1)), ((p.x1, p.y1), (p.x0, p.y1)),
                      ((p.x0, p.y1), (p.x0, p.y0))]
    _boxes(boxes)
    _lines(lines, k["outline"])
    ticks = []                                                                  # stops: ticks on the ruler
    for si, at in lay.stops:                    # (task 0786: was ``k`` – the palette's name, lost for the rest)
        x = lay.x_of(at)
        w = 2.5 if (STATE["part"] == S.STOP and STATE["hover"] == si) or STATE["busy"] == ("stop", si) else 1.5
        ticks.append(((x - w * sc, r0, x + w * sc, r0 + S.STOP_H * sc), (*base, 1.0)))
    _boxes(ticks)
    x = lay.x_of(lm.position)                                                   # "Now": the slider
    _lines([((x, S.HINT_H * sc), (x, r1))], (0.95, 0.30, 0.25, 0.95))
    size = 11 * sc
    for q in (0, 25, 50, 75, 100):
        _text(min(lay.x_of(q) + 3 * sc, region.width - 34 * sc), r0 + 7 * sc, f"{q} %", size,
              k["scale"])
    if lay.names:
        for p in lay.placed:
            _text(p.x0 + (S.END_PX + 4) * sc, p.y0 + (p.y1 - p.y0) / 2 - 4 * sc, p.bar.label, size,
                  clip=(p.x0 + 2 * sc, p.y0, p.x1 - 2 * sc, p.y1))
    said = STATE["said"]
    if not said and hv is not None and STATE["part"] == S.STOP and 0 <= hv < len(lm.stops):
        st = lm.stops[hv]
        said = f"Stop “{st.name}” at {st.at:.0f} % – drag it to move it"
    elif not said and hv is not None:
        said = next((S.hover_text(p.bar) for p in lay.placed if p.bar.index == hv), "")
    if lay.hidden:
        said = said or f"{lay.hidden} more bars below: make the window taller to see them"
    _text(S.PAD_X * sc, 6 * sc, said or HINT, size, k["text"])


def redraw() -> None:
    """Draw the strip again (a row or a slider changed somewhere). Nothing when the window is not open."""
    if bpy.app.background:
        return
    try:
        a = strip_area(window())
    except (ReferenceError, AttributeError):
        return
    if a is not None:
        a.tag_redraw()


# ---------------------------------------------------------------------------
# the strip's area: split off the page once the window has settled (timer steps, CLAUDE.md 8)
# ---------------------------------------------------------------------------

def watch() -> None:
    """Called by Edit lead motions…'s invoke: lay the strip out once the window is there (its first open makes the
    split; opened again it only hides the Text editor's own header and side bar). ``page_fit`` calls it again when the
    window has no strip – resized before its page was fitted (task 0821)."""
    if bpy.app.background or (STATE["watch"] is not None and bpy.app.timers.is_registered(STATE["watch"])):
        return
    tries = [0]

    def step():
        tries[0] += 1
        try:
            if not _step() and tries[0] < 120:
                return 0.1
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: the lead motions strip was not laid out:", exc)
        return None
    STATE["watch"] = step
    bpy.app.timers.register(step, first_interval=0.3)


def _step() -> bool:
    from . import areas as areas_
    from . import editors, ui_left
    win = window()
    if win is None or not editors.settled():
        return False
    areas = list(win.screen.areas)
    strip = strip_area(win)
    if strip is not None:
        sp = strip.spaces.active
        for name in ("show_region_header", "show_region_ui", "show_region_footer"):
            if getattr(sp, name, False):
                set_regions(strip, **{name: False})
        for name in ("show_line_numbers", "show_syntax_highlight", "show_word_wrap"):
            if getattr(sp, name, False):
                setattr(sp, name, False)
        page = next((a for a in areas if a.type == "VIEW_3D"), None)
        if page is not None:
            tools = next((r for r in page.regions if r.type == "TOOLS"), None)
            if tools is not None and abs(tools.width - (page.width - 4)) > 6:
                ui_left.fit_width(page, page.width - 4)
        return True
    if len(areas) == 1:
        a = areas[0]
        tools = next((r for r in a.regions if r.type == "TOOLS"), None)
        if tools is None or tools.width <= 1 or abs(tools.width - (a.width - 4)) > 6:
            return False                                  # the page is not fitted yet (ops_settings._settle)
        f = STRIP_PX * scale() / max(1, a.height)
        areas_.split(win, a, "HORIZONTAL", max(0.1, min(0.6, f)))
        STATE["split"] += 1
        return False
    low = min(areas, key=lambda x: x.y)
    if low.type == "VIEW_3D":
        low.type = STRIP_TYPE
        sp = low.spaces.active                            # its header never shows, not even for a step
        if getattr(sp, "show_region_header", False):
            set_regions(low, show_region_header=False)
    return False


def register() -> None:
    if _DRAW[0] is None:
        _DRAW[0] = bpy.types.SpaceTextEditor.draw_handler_add(_draw, (), "WINDOW", "POST_PIXEL")


def unregister() -> None:
    if _DRAW[0] is not None:
        bpy.types.SpaceTextEditor.draw_handler_remove(_DRAW[0], "WINDOW")
        _DRAW[0] = None
