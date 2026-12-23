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
"""

from __future__ import annotations

import bpy

from ..core import anim_bars as core
from ..core import ui_colours as U

# What is drawn on top of the bars, set by the operators (never by the drawing): the bar under the mouse, the bar
# being dragged or scrubbed, and the frame the scrub shows.
STATE = {"hover": None, "busy": None, "part": None, "mouse": None, "area": 0, "frame": None, "said": ""}

INK_NAME = (1.0, 1.0, 1.0, 0.95)       # names, today's
INK_HANDLE = (1.0, 1.0, 1.0, 0.55)
INK_END = (1.0, 1.0, 1.0, 0.30)
INK_OUTLINE = (1.0, 1.0, 1.0, 0.9)
INK_HINT = (0.85, 0.85, 0.85, 0.9)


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
             "CAMERA_MOVE": "◉"}

GREY = (0.52, 0.52, 0.52, 0.50)
HINT = "Drag the time line's top edge up to see all {n} steps"
_DRAW = [None]
_SHADER = [None]


def is_on(scene) -> bool:
    return scene is not None and bool(getattr(scene.fresing, "anim_bars", True))


def is_timeline(area) -> bool:
    return area is not None and area.type == "DOPESHEET_EDITOR" and getattr(area, "ui_type", "") == "TIMELINE"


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


_BARS = {"key": None, "at": 0.0, "bars": None}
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


def cached_bars(scene, a) -> list:
    """``bars_of`` for the drawing and the hover (0.3–0.5 ms in the app for 30 steps: a quarter of the budget), kept
    while nothing above changed and for at most ``FRESH_S``."""
    import time
    key = _key(a)
    now = time.monotonic()
    if _BARS["key"] != key or now - _BARS["at"] > FRESH_S:
        _BARS.update(key=key, at=now, bars=bars_of(scene, a))
    return _BARS["bars"]


def layout(region, scene, a, bars=None):
    """(Layout, View, bars) of ``a``'s bars in a time line region."""
    view = View(region, int(a.fps))
    bars = cached_bars(scene, a) if bars is None else bars
    return core.lay_out(bars, view.x_of, region.height, scale()), view, bars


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
    if not boxes:
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    if _FLAT[0] is None:
        _FLAT[0] = gpu.shader.from_builtin("FLAT_COLOR")
    pos, col, idx = [], [], []
    for (x0, y0, x1, y1), c in boxes:
        n = len(pos)
        pos += [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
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
    if not is_timeline(area) or not is_on(scene):
        return
    a = anim_of(scene)
    if a is None or not len(a.blocks):
        return
    try:
        _draw_bars(area, region, scene, a)
    except Exception as exc:  # noqa: BLE001 - a drawing must never stop the time line
        print("Fresing Render: step bars:", exc)


def _draw_bars(area, region, scene, a) -> None:
    import gpu
    lay, view, bars = layout(region, scene, a)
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
        import blf
        blf.size(0, size)
        blf.color(0, *inks["name"])
        blf.enable(0, blf.CLIPPING)                        # one size, colour and clipping switch for every name
        try:
            for p in shown:
                if p.width < 14 * s:
                    continue
                left = p.x0 + (6 if p.has_handle(s) else 2) * s
                sign = KIND_SIGN.get(p.bar.kind, "")
                blf.clipping(0, max(p.x0, 0.0), p.y0, min(p.x1 - 2 * s, w), p.y1)
                blf.position(0, max(left, 2 * s) if p.x0 < 0 else left, p.y0 + (lay.row_h - size * 0.75) / 2, 0)
                blf.draw(0, f"{sign} {p.bar.label}" if sign else p.bar.label)
        finally:
            blf.disable(0, blf.CLIPPING)
    if lay.hidden:
        msg = HINT.format(n=len(bars))
        _text(region.width - 340 * s, 6 * s, msg, 10 * s, colour=inks["hint"])
    show = busy if busy is not None else hover
    if show is not None:
        _tip(region, lay, show, scene, a, s)


def _tip(region, lay, index, scene, a, s) -> None:
    """The hover line (name, start, duration) beside the mouse, on a dark box."""
    from . import animation
    p = next((p for p in lay.placed if p.bar.index == index), None)
    if p is None:
        return
    b = a.blocks[index] if 0 <= index < len(a.blocks) else None
    text = STATE["said"] or core.tip(p.bar, animation.time_problem(a, b) if b is not None else "")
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
        if self.mode == "motion":
            sc.frame_set(f)
        else:
            sc.frame_current = f


# ---------------------------------------------------------------------------

def register() -> None:
    if _DRAW[0] is None:
        _DRAW[0] = bpy.types.SpaceDopeSheetEditor.draw_handler_add(_draw, (), "WINDOW", "POST_PIXEL")


def unregister() -> None:
    if _DRAW[0] is not None:
        bpy.types.SpaceDopeSheetEditor.draw_handler_remove(_DRAW[0], "WINDOW")
        _DRAW[0] = None
    _SHADER[0] = None
    STATE.update(hover=None, busy=None, part=None, mouse=None, area=0, frame=None, said="")
