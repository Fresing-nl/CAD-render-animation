"""Operators that draw hoses, cables and drag chains by clicking points (task 0240).

Three click pickers with the hover highlight of the other pickers (``hover.py``: the face under the mouse lights up
with its axis, the status line says what a click takes):

* **Draw hose / Draw cable** (``fresing.flex_draw`` kind HOSE / CABLE, 4 Motion > Hoses and drag chains): the
  fitting at end A, then any clips the hose runs through, then the fitting at end B; Enter finishes.
* **Draw drag chain** (``fresing.flex_draw`` kind CHAIN): the fixed end's bracket, then the moving end's bracket; it
  finishes by itself.
* **Draw cable route** (``fresing.cable_draw``, 4 Motion > Cables and paths): where it starts (a drum, or a point on a
  part), each sheave, roller or chute in order (on the side the cable passes – the same part again: the other side),
  then a flat face where it ends, or Enter for a free end.

In every picker: Backspace or Ctrl+Z takes the last click back, Esc or a right-click stops without drawing anything,
the middle mouse and the wheel move the view. Task 0715: what to click next shows at the top of the view as well as in
the status bar (``BANNER``); a click outside the view's picture – the navigation gizmo, the left or right panel, a menu,
another area – does its own work and the pick goes on. The work is in ``flex.draw_hose``, ``flex.draw_chain`` and
``paths.draw_cable``; a whole drawing is one undo step.

Also here: **Replaces CAD part** / **Show it again** for a drawn item (``drawn.replace`` / ``drawn.unreplace``) and
**Flip bend** for a drawn chain.
"""

from __future__ import annotations

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, StringProperty

from ..core.words import plural
from . import build, drawn, flex, hover, logic, paths, round_parts, route_help
from ..core import units_text as ut
from .ops_motion import over_panel

HELP = "Backspace: undo the last click.  Esc / right-click: stop.  Middle mouse / scroll: move the view"

#: task 0761: a mouse move works at most this long on what a click would do (a big part's roundness: in steps on the
#: pick's timer instead, the words come when it is known); a click this long before it says "Looking at …"
HOVER_BUDGET = 0.02
STEP_BUDGET = 0.025
CLICK_BUDGET = 0.4


#: the kind a drawn item starts with (task 0243; core/flex_kinds.py): the size is then the nearest standard one
DEFAULT_KIND = {"HOSE": "HYDRAULIC", "CABLE": "MACHINE", "CHAIN": "OPEN", "ROUTE": "ROPE"}


#: task 0715 (0665 F1 row 4): the last refusal of Draw cable route, shown whole in 4 Motion > Cables and paths while it
#: is still the newest message (runtime only, nothing saved)
NOTICE = {"text": ""}

#: task 0851e: what makes the route refused last possible – the wheel to pass on its other side (``paths.route_check``'s
#: way out + its "key"), or {} – and "ask": the panel's button was pressed (the running pick does it at its next event)
WAY_OUT = {"fix": None, "ask": False, "refused": False}


def _say(context, op, text: str, level: str = "INFO") -> None:
    context.scene.fresing.last_message = text
    op.report({level}, text)


def notice(scene) -> str:
    """The last refusal of Draw cable route, while no newer message has come (task 0715)."""
    text = NOTICE.get("text") or ""
    return text if text and scene.fresing.last_message == text else ""


def way_out(scene) -> tuple:
    """(the refusal shown came from a pick that still runs, the wheel its button turns to the other side or None)."""
    on = bool(WAY_OUT["refused"]) and bool(notice(scene)) and hover.active()
    return on, (WAY_OUT["fix"] if on else None)


def _no_way_out() -> None:
    WAY_OUT.update(fix=None, ask=False, refused=False)


def _name(ob) -> str:
    return ob.get(build.PROP_NAME, ob.name) if ob is not None else ""


def _refuse(scene):
    """What a draw picker will not take: a drawn object, a hose, chain or cable part (their own shapes)."""
    taken = {ob.name for ob in flex.flex_parts(scene)} | {ob.name for ob in paths.cable_parts(scene)}

    def refuse(ob, _o, _d):
        if drawn.is_drawn(ob) or ob.name in taken:
            return "a hose, cable or chain itself – click the part it is fixed to"
        return ""
    return refuse


# ---------------------------------------------------------------------------
# task 0715: where a click counts, and the next click's words at the top of the view
# ---------------------------------------------------------------------------

BANNER = {"text": "", "alert": False, "handle": None}     # what the running pick shows at the top of its view
GIZMO_ROOM = 1.6                        # the navigation gizmo's corner: so many times its size, from the top right


def _gizmo_corner(context, region, event) -> bool:
    """The mouse is over the navigation gizmo (the axes and the zoom / move / camera / view buttons under it) at the
    top right of the view."""
    space = context.space_data
    if space is None or getattr(space, "type", "") != "VIEW_3D":
        return False
    if not (space.show_gizmo and space.show_gizmo_navigate):
        return False
    prefs = context.preferences
    scale = prefs.system.ui_scale or 1.0
    size = float(getattr(prefs.view, "gizmo_size_navigate_v3d", 80)) * scale
    right = region.x + region.width
    for r in context.area.regions:                  # a side panel over the view (region overlap) pushes it left
        if r.type == "UI" and r.width > 1 and r.x > region.x and r.x < right:
            right = r.x
    top = region.y + region.height
    return right - GIZMO_ROOM * size <= event.mouse_x < right and \
        top - (GIZMO_ROOM * size + 4 * 30.0 * scale) <= event.mouse_y < top


def in_view(context, event) -> bool:
    """A click lands on the model's picture: inside this 3D view's main region, not on a panel, header or toolbar laid
    over it, and not on the navigation gizmo. Everything else (another area, a menu, the top bar, the left or right
    panel, the gizmo) passes on to Blender."""
    from .ops_motion import _inside
    area = context.area
    if area is None or area.type != "VIEW_3D" or over_panel(context, event):
        return False
    region = next((r for r in area.regions if r.type == "WINDOW" and _inside(r, event)), None)
    return region is not None and not _gizmo_corner(context, region, event)


def _draw_banner() -> None:
    """The running pick's words at the top left of its view, wrapped to the view's width (red: a refusal)."""
    text = BANNER.get("text") or ""
    if not text or not hover.active():
        return
    try:
        import blf
        import gpu
        from gpu_extras.batch import batch_for_shader
        import textwrap
        region = bpy.context.region
        if region is None or bpy.context.area is None or bpy.context.area.as_pointer() != BANNER.get("area"):
            return
        scale = bpy.context.preferences.system.ui_scale or 1.0
        font = 0
        blf.size(font, 14 * scale)
        cw = max(1.0, blf.dimensions(font, "abcdefghijklmnopqrstuvwxyz")[0] / 26.0)
        room = max(200.0, region.width - 300.0 * scale)
        lines = textwrap.wrap(text, max(20, int(room / cw)))[:8]
        lh = 20 * scale
        pad = 8 * scale
        x = 16 * scale
        top = region.height - 16 * scale
        w = max(blf.dimensions(font, ln)[0] for ln in lines) if lines else 0.0
        box = [(x - pad, top - lh * len(lines) - pad), (x + w + pad, top - lh * len(lines) - pad),
               (x + w + pad, top + pad * 0.5), (x - pad, top + pad * 0.5)]
        flat = gpu.shader.from_builtin("UNIFORM_COLOR")
        gpu.state.blend_set("ALPHA")
        flat.uniform_float("color", (0.05, 0.05, 0.05, 0.82))
        batch_for_shader(flat, "TRI_FAN", {"pos": box}).draw(flat)
        col = (1.0, 0.45, 0.4) if BANNER.get("alert") else (1.0, 1.0, 1.0)
        blf.color(font, *col, 1.0)
        for k, ln in enumerate(lines):
            blf.position(font, x, top - lh * (k + 1) + 4 * scale, 0)
            blf.draw(font, ln)
        gpu.state.blend_set("NONE")
    except Exception:  # noqa: BLE001 - drawing must never break the view
        pass


def _banner_on(context) -> None:
    _banner_off(context)
    BANNER.update(text="", alert=False, area=context.area.as_pointer() if context.area is not None else 0)
    BANNER["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw_banner, (), "WINDOW", "POST_PIXEL")


def _banner_off(context=None) -> None:
    h = BANNER.get("handle")
    BANNER.update(text="", alert=False, handle=None)
    if h is not None:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(h, "WINDOW")
        except (ValueError, RuntimeError):
            pass
        _banner_redraw(context)


def _banner_redraw(context) -> None:
    try:
        if context is not None and context.area is not None:
            context.area.tag_redraw()
    except (AttributeError, ReferenceError):
        pass


class _Picker:
    """The modal part the three pickers share: hover, keys, the clicks kept as object names + numbers."""

    _also_point = None                      # Carry a part can pick a box load as well as a CAD part

    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        scene = context.scene
        return scene is not None and hasattr(scene, "fresing") and scene.fresing.model_count > 0

    def _begin(self, context, prompt: str):
        if context.area is None or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Use this from the 3D view")
            return {"CANCELLED"}
        self._clicks = []                       # [(object name, polygon, location, normal)]
        self._hidden = []                       # the CAD part it will replace: hidden while clicking (it lies on the
        target = _replace_target(context, getattr(self, "replace", ""))      # fittings and brackets)
        hide = [p for p in (drawn.replace_targets(context.scene, target) if target is not None else [])
                if p.visible_get()]
        logic.set_visible_flags_many(hide, True)
        self._hidden += [p.name for p in hide]
        context.window.cursor_modal_set("EYEDROPPER")
        hover.start(context, self, "", refuse=_refuse(context.scene),
                    point=self._also_point is not None, also=self._also_point)
        _banner_on(context)
        self._status(context, prompt)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _status(self, context, text: str, alert: bool = False) -> None:
        hover.prompt(context, f"{text}.  {HELP}" if not text.endswith(".") else f"{text}  {HELP}")
        BANNER.update(text=text, alert=alert)
        _banner_redraw(context)

    def _end(self, context) -> None:
        hover.end(self, context)
        _banner_off(context)
        back = [context.scene.objects.get(name) for name in getattr(self, "_hidden", [])]
        logic.set_visible_flags_many([ob for ob in back if ob is not None and not ob.get(build.PROP_EXCLUDED)], False)
        self._hidden = []
        try:
            context.window.cursor_modal_restore()
            context.workspace.status_text_set(None)
        except Exception:                       # noqa: BLE001 - the window may be gone (file closed)
            pass

    def _spots(self, scene) -> list:
        """The clicks as spots, worked out now (the parts may have moved meanwhile: the view was turned only)."""
        out = []
        for name, poly, loc, nrm in self._clicks:
            ob = scene.objects.get(name)
            if ob is None:
                raise drawn.DrawError("A part you clicked is gone: draw it again.")
            out.append(drawn.spot(ob, poly, loc, nrm))
        return out

    def modal(self, context, event):
        if not hover.active():                  # undo, a file opened, another pick: the pick has ended under us
            self._end(context)
            _say(context, self, f"{self.bl_label} stopped (Undo, another pick or another file ended it): nothing was "
                 f"drawn. Press '{self.bl_label}' to start again")
            return {"CANCELLED"}
        hover.on_event(self, context, event)
        self._after_move(context)
        if event.value == "PRESS" and (event.type in {"ESC", "RIGHTMOUSE"}):
            self._end(context)
            _say(context, self, "Stopped: nothing was drawn")
            return {"CANCELLED"}
        if event.value == "PRESS" and (event.type == "BACK_SPACE" or (event.type == "Z" and event.ctrl)):
            self._take_back()
            self._status(context, self._next_prompt(context))
            return {"RUNNING_MODAL"}
        if event.value == "PRESS" and event.type in {"RET", "NUMPAD_ENTER", "SPACE"}:
            return self._enter(context)
        if event.type != "LEFTMOUSE" or event.value != "PRESS" or not in_view(context, event):
            return {"PASS_THROUGH"}            # task 0715: the gizmo, a panel, a menu, another area do their own work
        res = hover.pick(context, event, also=self._also_point)
        if res is None:
            self._status(context, "Missed the model: " + self._next_prompt(context)[0].lower()
                         + self._next_prompt(context)[1:])
            return {"RUNNING_MODAL"}
        ob, index, loc, normal = res
        why = _refuse(context.scene)(ob, None, None)
        if why:
            self._status(context, f"'{_name(ob)}' is {why}")
            return {"RUNNING_MODAL"}
        return self._click(context, ob, index, tuple(loc), tuple(normal))

    # each picker: _next_prompt(context), _click(...), _enter(context), _make(context)

    def _take_back(self) -> None:
        if self._clicks:
            self._clicks.pop()

    def _after_move(self, context) -> None:
        pass

    def _click(self, context, ob, index, loc, normal):
        try:
            sp = drawn.spot(ob, index, loc, normal)
        except drawn.DrawError as exc:
            self._status(context, str(exc))
            return {"RUNNING_MODAL"}
        self._clicks.append((ob.name, index, loc, normal))
        self._status(context, drawn.spot_words(sp, "Taken") + ". " + self._next_prompt(context))
        return self._after_click(context)

    def _after_click(self, context):
        return {"RUNNING_MODAL"}

    def _enter(self, context):
        return {"RUNNING_MODAL"}

    def _finish(self, context):
        self._end(context)
        try:
            return self._make(context)
        except (flex.FlexError, paths.PathError, drawn.DrawError) as exc:
            if isinstance(self, FRESING_OT_cable_draw):
                NOTICE["text"] = str(exc)
            _say(context, self, str(exc), "WARNING")
            return {"CANCELLED"}


def _replace_target(context, name: str):
    ob = context.scene.objects.get(name) if name else None
    return ob if ob is not None and ob.get(build.PROP_KIND) == "part" else None


class FRESING_OT_flex_draw(_Picker, bpy.types.Operator):
    """Draws a hose by clicking: first the fitting at end A, then (if you like) the clips it runs through, then the
    fitting at end B, then press Enter. The hose gets a sensible length and follows the motion like a hose read from
    the CAD file. For hoses and cables your CAD model does not have"""

    bl_idname = "fresing.flex_draw"
    bl_label = "Draw hose"

    kind: EnumProperty(name="Kind", default="HOSE", options={"SKIP_SAVE"},
                       items=[("HOSE", "Hose", "A hose: click its two fittings (and clips between)"),
                              ("CABLE", "Cable", "A soft cable that hangs: click its two ends (and clips between)"),
                              ("CHAIN", "Drag chain", "A drag chain: click its two brackets")],
                       description="What to draw")
    replace: StringProperty(name="Replaces", default="", options={"SKIP_SAVE"},
                            description="The simplified CAD part the drawn one replaces (hidden while it is drawn)")

    @classmethod
    def description(cls, context, properties):
        if properties.replace:
            what = "drag chain: click its two brackets" if properties.kind == "CHAIN" else \
                "hose: click its fitting at end A, any clips, its fitting at end B, then press Enter"
            return (f"Draws a {what}. It replaces the simplified CAD part you selected: that part hides while you "
                    "click, so the parts under it can be clicked, and stays hidden for good while the drawn one is "
                    "there")
        if properties.kind == "CHAIN":
            return ("Draws a drag chain by clicking its two brackets: first the bracket of the fixed end, then the "
                    "bracket on the part that moves. The app draws the links; they roll with the axis. Then set the "
                    "bend radius and the links under the list")
        if properties.kind == "CABLE":
            return ("Draws a soft cable that hangs between two ends: click where it starts, then (if you like) the "
                    "clips it runs through, then where it ends, then press Enter. It follows the motion")
        return " ".join(cls.__doc__.split())

    def invoke(self, context, event):
        return self._begin(context, self._next_prompt(context))

    def _next_prompt(self, context) -> str:
        n = len(getattr(self, "_clicks", []))
        if self.kind == "CHAIN":
            return ("1 of 2: click the bracket of the chain's FIXED end" if n == 0 else
                    "2 of 2: click the bracket on the part that MOVES")
        word = "cable" if self.kind == "CABLE" else "hose"
        if n == 0:
            return f"Click the fitting at end A of the {word}"
        if n == 1:
            return f"Click a clip the {word} runs through, or the fitting at end B"
        return (f"{plural(n, 'point')} clicked: click another clip or end B, or press Enter: the last click is "
                "end B")

    def _after_click(self, context):
        if self.kind == "CHAIN" and len(self._clicks) >= 2:
            return self._finish(context)
        return {"RUNNING_MODAL"}

    def _enter(self, context):
        if self.kind == "CHAIN" or len(self._clicks) < 2:
            self._status(context, "Not yet: " + self._next_prompt(context)[0].lower() + self._next_prompt(context)[1:])
            return {"RUNNING_MODAL"}
        return self._finish(context)

    def _make(self, context):
        scene = context.scene
        spots = self._spots(scene)
        target = _replace_target(context, self.replace)
        if self.kind == "CHAIN":
            item, notes = flex.draw_chain(scene, spots[0], spots[1], replace=target)
            item.chain_kind = DEFAULT_KIND["CHAIN"]            # task 0243: an open chain, the nearest size
            what = f"Drag chain '{item.name}' drawn: {plural(item.count, 'link')}, bend radius " \
                   f"{ut.mm(item.radius)} – move the axis and it rolls"
        else:
            item, notes = flex.draw_hose(scene, spots, soft=self.kind == "CABLE", replace=target)
            item.hose_kind = DEFAULT_KIND[self.kind]           # task 0243: the size nearest the fitting's Ø
            word = "Cable" if self.kind == "CABLE" else "Hose"
            clips = f", through {plural(len(item.clips), 'clip')}" if len(item.clips) else ""
            what = f"{word} '{item.name}' drawn: {ut.mm(item.length)} long{clips} – move a joint and it " \
                   "follows"
        for note in notes:
            self.report({"WARNING"}, note)
        _say(context, self, what)
        return {"FINISHED"}


def click_does(scene, clicks: list, ob, index, loc, normal, budget=None) -> tuple:
    """What a click on ``ob`` does in a Draw cable route pick with ``clicks`` so far (task 0715, 0665 F1 rows 2, 3):
    ("start" | "side" | "grip" | "tensioner" | "wheel" | "end" | "refused", the words for the hover, extra: the
    tensioner / the point on the rim). Task 0851e: a flat face of a part round all the way (a sheave's side) is that
    part – only a flat face that belongs to no round part ends the cable; right on its axis it says no side, so the
    click is refused there (a cable that comes straight down on the middle of a round lid still ends on it). ``budget`` (seconds, task 0761): ("wait", "", None) when the part's roundness
    is not worked out within it (``round_parts``)."""
    from . import grips
    if not clicks:
        return "start", "", None
    name = _name(ob)
    if clicks[-1][0] == ob.name and len(clicks) > 1:
        return "side", "a click: the cable passes on its other side", None
    if grips.is_track_part(scene, ob):
        return "grip", "a click: the cable runs through this tensioner's grip", None
    tens = paths._tensioner_of(ob)
    try:
        sp = drawn.spot(ob, index, loc, normal)
    except drawn.DrawError as exc:
        return "refused", str(exc), None
    round_ = sp["round"] and round_parts.has_axis(ob)        # (``paths._axis_of`` is not None)
    if tens is not None and (not round_ or drawn._named_like_track(ob, tens)):
        return "tensioner", f"a click takes the cable rollers between the tracks of '{paths._bare(_name(tens))}'", tens
    if round_:
        return "wheel", "a click: the cable runs over it on this side", None
    rim = drawn.end_cap_hit(ob, loc, budget)
    if rim is round_parts.WAIT:
        return "wait", "", None
    if rim is not None:
        return "wheel", f"a click: the cable runs over '{name}' on this side of it", rim
    if route_help.on_axis(ob, loc, budget) is True:
        come = np.asarray(loc, dtype=float) - np.asarray(clicks[-1][2], dtype=float)
        axis = drawn._round_about(ob, budget)[1]
        if abs(float(come @ axis)) < 0.7 * float(np.linalg.norm(come)):
            return "refused", "click nearer its rim, on the side where the cable passes", None
    return "end", "Flat face – a click here ENDS the cable", None


class FRESING_OT_cable_draw(_Picker, bpy.types.Operator):
    """Draws a cable route by clicking: where it starts (a drum, the top of a carousel's coil, or a point on a part),
    then each sheave, roller or chute it runs over, in order (on the side the cable passes; click a part again for the
    other side) – a tensioner with one click on it (its cable rollers join) –, then a flat face where it ends, or press
    Enter for a free end. It runs, turns its wheels and pays out like a cable read from the CAD file; a carousel also
    gets its layers, and its loading arm follows"""

    bl_idname = "fresing.cable_draw"
    bl_label = "Draw cable route"

    replace: StringProperty(name="Replaces", default="", options={"SKIP_SAVE"},
                            description="The simplified CAD part the drawn cable replaces (hidden while it is drawn)")
    wind: BoolProperty(name="Layers on the drum", default=False, options={"SKIP_SAVE"},
                       description="A drum or carousel the cable starts on also gets its layers of cable "
                                   "(4 Motion > Drums and carousels)")

    def invoke(self, context, event):
        self._ended = False
        self._groups = []                       # task 0715: how many stops each click added (a tensioner: its rollers)
        self._words = {}                        # (part, face kind) -> what a click there does (the hover's words)
        self._pending = ""                      # task 0761: a part whose roundness is worked out in steps (timer)
        self._looking = None                    # … a click that waits for it: (part, polygon, location, normal)
        self._timer = None
        self._last_end = None                   # task 0851e: the end click of the route refused last (None: a free end)
        _no_way_out()
        return self._begin(context, self._next_prompt(context))

    def _end(self, context) -> None:
        self._stop_timer(context)
        _no_way_out()
        super()._end(context)

    def _stop_timer(self, context) -> None:
        if getattr(self, "_timer", None) is not None:
            try:
                context.window_manager.event_timer_remove(self._timer)
            except (ValueError, RuntimeError, ReferenceError):
                pass
            self._timer = None

    def _wait_for(self, context, ob) -> None:
        """Work ``ob``'s roundness out in steps, on the pick's timer (task 0761)."""
        self._pending = ob.name
        self._keep_timer(context)

    def _keep_timer(self, context) -> None:
        """The pick's timer runs while something waits for it (an event without a window starts it at the next one)."""
        if self._timer is None:
            wm = context.window_manager
            win = context.window or (wm.windows[0] if len(wm.windows) else None)
            if win is not None:
                self._timer = wm.event_timer_add(0.01, window=win)

    def modal(self, context, event):
        if self._pending and self._timer is None:
            self._keep_timer(context)
        if event.type == "TIMER":
            if not hover.active():
                return super().modal(context, event)
            return self._tick(context) if self._pending else {"PASS_THROUGH"}
        if hover.active() and self._looking is None and WAY_OUT["fix"] is not None and (
                WAY_OUT["ask"] or event.type == "F" and event.value == "PRESS" and in_view(context, event)):
            return self._take_way_out(context)
        if self._looking is not None and event.value == "PRESS":
            name = self._looking[0]
            if event.type == "ESC":             # task 0761: Esc stops the looking (the pick goes on)
                self._looking, self._pending = None, ""
                self._stop_timer(context)
                self._status(context, f"Stopped looking at '{name}': nothing taken. " + self._next_prompt(context))
                return {"RUNNING_MODAL"}
            if event.type in {"LEFTMOUSE", "RET", "NUMPAD_ENTER", "SPACE", "BACK_SPACE", "Z"} and (
                    event.type != "LEFTMOUSE" or in_view(context, event)):
                self._status(context, self._looking_words(name))
                return {"RUNNING_MODAL"}
        return super().modal(context, event)

    @staticmethod
    def _looking_words(name: str) -> str:
        return f"Looking at '{name}' (a big part: is it round all the way?) …  Esc stops"

    def _tick(self, context):
        """A step of the waiting part's roundness; when it is known, the hover's words – or the waiting click."""
        ob = context.scene.objects.get(self._pending)
        if ob is None or ob.data is None:
            self._pending, self._looking = "", None
            self._stop_timer(context)
            return {"RUNNING_MODAL"}
        if not round_parts.advance(ob.data, STEP_BUDGET):
            return {"RUNNING_MODAL"}
        self._pending = ""
        self._stop_timer(context)
        self._words = {}
        if self._looking is not None:
            name, index, loc, normal = self._looking
            self._looking = None
            part = context.scene.objects.get(name)
            if part is not None:
                return self._click(context, part, index, loc, normal)
        self._after_move(context)
        return {"RUNNING_MODAL"}

    def _next_prompt(self, context) -> str:
        n = len(getattr(self, "_clicks", []))
        if n == 0:
            return "Click where the cable starts: a drum, the top of a carousel's coil, or a point on a part"
        return (f"{plural(n - 1, 'stop')} so far: click the next sheave, roller or chute where the cable passes it – its rim "
                "or its side (wrong side? the same one again, or Flip side in the panel later); a tensioner: one click "
                "on it takes the cable rollers between its tracks. A flat face of anything else ends the cable, Enter: a "
                "free end")

    def _take_back(self) -> None:
        k = self._groups.pop() if getattr(self, "_groups", None) else 1
        del self._clicks[max(0, len(self._clicks) - k):]
        self._ended = False

    def _add(self, entries: list) -> None:
        self._clicks.extend(entries)
        self._groups.append(len(entries))

    def _before(self) -> np.ndarray:
        """Where the cable comes from before the next click: the last click."""
        return np.asarray(self._clicks[-1][2], dtype=float)

    def _after_move(self, context) -> None:
        """The hover's words say what a click does in this route (task 0715): a flat face ends the cable."""
        h = hover.current()
        if h is None or not h.part or h.refused or not getattr(self, "_clicks", None):
            return
        ob = context.scene.objects.get(h.part)
        if ob is None:
            return
        # task 0851e: right on a wheel's axis a click says no side, beside it it does – one face, two answers
        middle = h.kind == "flat" and bool(h.at) and ob.type == "MESH" and ob.data is not None and \
            round_parts.ready(ob.data) and route_help.on_axis(ob, h.at, HOVER_BUDGET) is True
        key = (h.part, h.face, len(self._clicks), self._clicks[-1][0], middle)
        words = self._words.get(key)
        if words is None:
            what, words, _x = self._hover_what(context, ob, h)
            if what == "wait":                  # task 0761: not known yet – the hover's own words; worked out in steps
                self._wait_for(context, ob)
                return
            if len(self._words) > 256:
                self._words = {}
            self._words[key] = words            # (task 0761: kept for every face met – coming back costs nothing)
        name = h.text.split(":", 1)[0]
        text = f"{name}: {words}"
        if words and h.text != text:
            h.text = text                       # (the hover draws it beside the mouse; the view's words stay)
            _banner_redraw(context)

    def _hover_what(self, context, ob, h) -> tuple:
        """``click_does`` for the face under the mouse, at the place of the mouse (task 0851e: the middle of a sheave's
        side lies on its axis – the hover said "ENDS the cable" where the click took the sheave)."""
        n, starts, tris, co = hover._mesh(ob.data)
        if h.face < 0 or h.face + 1 >= len(starts):
            return "", "", None
        pts = co[tris[int(starts[h.face]):int(starts[h.face + 1])].reshape(-1)].astype(float)
        w = np.array(ob.matrix_world, dtype=float)
        loc = h.at or (pts.mean(axis=0) @ w[:3, :3].T + w[:3, 3] if len(pts) else w[:3, 3])
        a, b, c = (pts[:3] @ w[:3, :3].T) if len(pts) >= 3 else (np.zeros(3),) * 3
        nrm = np.cross(b - a, c - a)
        nrm = nrm / (np.linalg.norm(nrm) or 1.0)
        return click_does(context.scene, self._clicks, ob, int(starts[h.face]), tuple(loc), tuple(nrm),
                          budget=HOVER_BUDGET)

    def _click(self, context, ob, index, loc, normal):
        if not self._clicks:
            return super()._click(context, ob, index, loc, normal)
        what, words, extra = click_does(context.scene, self._clicks, ob, index, loc, normal, budget=CLICK_BUDGET)
        name = _name(ob)
        if what == "wait":                      # task 0761: a big part – said at the top of the view, Esc stops it
            self._looking = (ob.name, index, loc, normal)
            self._wait_for(context, ob)
            self._status(context, self._looking_words(name))
            return {"RUNNING_MODAL"}
        if what == "refused":
            self._status(context, f"'{name}': {words}" if name not in words else words, alert=True)
            return {"RUNNING_MODAL"}
        if what == "wheel":                     # task 0851e: a sheave's side, hub or pin: its groove, on that side
            ob, hit = route_help.meant_wheel(context.scene, ob, extra if extra is not None else loc)
            loc, extra, name = tuple(float(v) for v in hit), None, _name(ob)
            if self._clicks[-1][0] == ob.name and len(self._clicks) > 1:
                what = "side"
        if what == "side":
            self._add([(ob.name, index, loc, normal)])          # the same part again: the other side
            self._status(context, f"'{name}': the cable passes on its other side. " + self._next_prompt(context))
            return {"RUNNING_MODAL"}
        if what == "tensioner":
            got = drawn.tensioner_rollers(context.scene, ob, self._before(), 0.5 * paths.DRAWN_DIAMETER)
            taken = {c[0] for c in self._clicks[1:]}
            got = [(r, hit) for r, hit in got if r.name not in taken]
            if not got:
                self._status(context, f"'{paths._bare(_name(extra))}' has no cable rollers between its tracks that "
                             "the app can find: click each roller the cable runs over, in order", alert=True)
                return {"RUNNING_MODAL"}
            self._add([(r.name, -1, tuple(hit), (0.0, 0.0, 1.0)) for r, hit in got])
            names = ", ".join(f"'{_name(r)}'" for r, _h in got)
            self._status(context, f"'{paths._bare(_name(extra))}': {plural(len(got), 'cable roller')} taken "
                         f"({names}). " + self._next_prompt(context))
            return {"RUNNING_MODAL"}
        if what in ("grip", "wheel"):
            hit = tuple(extra) if extra is not None else loc
            self._add([(ob.name, index, hit, normal)])
            self._status(context, f"Taken: '{name}'. " + self._next_prompt(context))
            return {"RUNNING_MODAL"}
        # a flat face: the end
        if len(self._clicks) < 2:
            first = np.asarray(self._clicks[0][2], dtype=float)
            if float(np.linalg.norm(np.asarray(loc, dtype=float) - first)) < 0.1:
                self._status(context, "That is where the cable starts: click a sheave, roller or chute first, or a "
                             "flat face further on where it ends", alert=True)
                return {"RUNNING_MODAL"}
        self._add([(ob.name, index, loc, normal)])
        self._ended = True
        return self._try_finish(context)

    def _enter(self, context):
        if len(self._clicks) < 2:
            self._status(context, "Not yet: click the start and at least one sheave, roller or chute (or a flat "
                         "face where the cable ends)", alert=True)
            return {"RUNNING_MODAL"}
        self._ended = False
        return self._try_finish(context)

    def _try_finish(self, context):
        """Task 0715: the route is checked before the pick ends; a refusal keeps the clicks (Backspace, go on)."""
        fix = None
        try:
            start, wheels, end = self._route(context.scene)
            why, fix = paths.route_check(context.scene, start, wheels, end, paths.DRAWN_DIAMETER,
                                         replace=_replace_target(context, self.replace))
        except (paths.PathError, drawn.DrawError) as exc:
            why = str(exc)
        if why:
            self._last_end = self._clicks[-1] if self._ended else None
            if self._ended:                     # the end click goes: the route may go on from the last stop
                self._take_back()
            text = "Not drawn yet: " + why
            NOTICE["text"] = text
            # task 0851e: the way out – one wheel on its other side (F, or the button), else the app finds the stations
            self._status(context, text + (f" Press F: the other side of '{fix['name']}'." if fix else
                                          " Or stop and press 'Lay line…' > Find stations: the app looks for what the "
                                          "cable runs over."), alert=True)
            _say(context, self, text, "WARNING")
            WAY_OUT.update(fix=fix, ask=False, refused=True)
            return {"RUNNING_MODAL"}
        return self._finish(context)

    def _take_way_out(self, context):
        """Task 0851e: the wheel the refusal named goes on its other side, and the route is drawn to the end it had."""
        fix, last = WAY_OUT["fix"], self._last_end
        _no_way_out()
        self._other_side(context.scene, fix["index"])
        self._ended = last is not None
        if last is not None:
            self._add([last])
        _banner_redraw(context)
        return self._try_finish(context)

    def _other_side(self, scene, index: int) -> None:
        """Turn wheel ``index`` of ``_route``'s wheels (-1: the drum) to its other side: its second click comes or goes."""
        at = self._clicks_of()
        k = at[index] if index >= 0 else 0
        if index >= 0 and k + 1 < len(self._clicks) and self._clicks[k + 1][0] == self._clicks[k][0]:
            del self._clicks[k + 1]             # (clicked twice: one of the two goes)
            step = -1
        else:
            self._clicks.insert(k + 1, self._clicks[k])
            step = 1
        if index < 0:
            self._groups.insert(0, 1)
            return
        n = 1
        for g, count in enumerate(self._groups):    # (the groups count the clicks after the start)
            n += count
            if k < n:
                self._groups[g] += step
                if self._groups[g] <= 0:
                    del self._groups[g]
                break

    def _clicks_of(self) -> list:
        """For each of ``_route``'s wheels the place of its (first) click in ``_clicks`` (without an end click)."""
        out, last = [], ""
        for k, c in enumerate(self._clicks[1:], start=1):
            if out and last == c[0]:
                continue
            if k == 1 and c[0] == self._clicks[0][0]:
                continue
            out.append(k)
            last = c[0]
        return out

    def _route(self, scene) -> tuple:
        """(start spot, wheels, end spot or None) as ``paths.draw_cable`` takes them, from the clicks."""
        clicks = list(self._clicks)
        name, poly, loc, nrm = clicks[0]
        ob = scene.objects.get(name)
        if ob is None:
            raise drawn.DrawError("A part you clicked is gone: draw it again.")
        start = drawn.spot(ob, poly, loc, nrm)
        end = None
        if self._ended:
            n2, p2, l2, m2 = clicks.pop()
            if scene.objects.get(n2) is None:
                raise drawn.DrawError("A part you clicked is gone: draw it again.")
            end = drawn.spot(scene.objects[n2], p2, l2, m2)
        wheels = []
        for k, (n2, _p2, l2, _m2) in enumerate(clicks[1:]):
            if wheels and wheels[-1][0].name == n2:
                wheels[-1] = (wheels[-1][0], wheels[-1][1], not wheels[-1][2])
                continue
            if k == 0 and n2 == name:           # the drum clicked again: it wraps the other way
                start["flip"] = not start.get("flip", False)
                continue
            if scene.objects.get(n2) is None:
                raise drawn.DrawError("A part you clicked is gone: draw it again.")
            wheels.append((scene.objects[n2], np.asarray(l2, dtype=float), False))
        return start, wheels, end

    def _make(self, context):
        scene = context.scene
        start, wheels, end = self._route(scene)
        target = _replace_target(context, self.replace)
        item, notes = paths.draw_cable(scene, start, wheels, end, joint=scene.fresing.cable_speed, replace=target,
                                       wind=self.wind)
        item.cable_kind = DEFAULT_KIND["ROUTE"]                # task 0243: a wire rope, the size nearest its Ø
        for note in notes[2:]:
            self.report({"WARNING"}, note)
        _say(context, self, f"Cable '{item.name}' drawn over "
             f"{plural(len(item.contacts), 'sheave, roller or chute', 'sheaves, rollers or chutes')}"
             f" ({ut.m(item.length, 2)}): give it a speed with a Run motor step")
        text, level = paths.status(scene, paths.find(scene, item.name) or item)
        if level == "WARN" and text.startswith("does not reach"):       # task 0851e
            _say(context, self, f"Cable '{item.name}' drawn, but it {text}", "WARNING")
        paths.ask_what_turns(context, item)
        return {"FINISHED"}


class FRESING_OT_cable_draw_other_side(bpy.types.Operator):
    """Passes the wheel the message names on its other side and draws the cable: the same as key F in the 3D view. Your
    other clicks stay as they are"""

    bl_idname = "fresing.cable_draw_other_side"
    bl_label = "Other side of this wheel"
    bl_options = {"INTERNAL"}                   # (it only tells the running pick: the pick's own undo step has the cable)

    @classmethod
    def poll(cls, context):
        return context.scene is not None and hasattr(context.scene, "fresing") and way_out(context.scene)[1] is not None

    def execute(self, context):
        WAY_OUT["ask"] = True                   # (the pick takes it at its next event: the mouse moving off the button)
        return {"FINISHED"}


# ---------------------------------------------------------------------------
# replace a simplified CAD part, flip a drawn chain's bend
# ---------------------------------------------------------------------------

def _drawn_item(context, target: str):
    scene = context.scene
    it = paths.active(scene) if target == "CABLE" else flex.active(scene)
    return it if it is not None and it.drawn else None


def _picked_part(context):
    ob = context.view_layer.objects.active
    if ob is None or ob.get(build.PROP_KIND) != "part" or drawn.is_drawn(ob) or not ob.select_get():
        return None
    return ob


class FRESING_OT_drawn_replace(bpy.types.Operator):
    """Hides the simplified CAD part you selected for good – in the view, in renders, in the clash check and in the
    web 3D model – while this drawn hose, cable or chain takes its place. Click the CAD part in the 3D view first
    (one link of a chain is enough). It shows again when you remove the drawn one"""

    bl_idname = "fresing.drawn_replace"
    bl_label = "Replaces selected CAD part"
    bl_options = {"REGISTER", "UNDO"}

    target: EnumProperty(name="List", default="FLEX", options={"SKIP_SAVE"},
                         items=[("FLEX", "Hoses and drag chains", ""), ("CABLE", "Cables", "")],
                         description="Which list's chosen item replaces the part")

    @classmethod
    def poll(cls, context):
        return _drawn_item(context, "FLEX") is not None or _drawn_item(context, "CABLE") is not None

    def execute(self, context):
        item = _drawn_item(context, self.target)
        ob = _picked_part(context)
        if item is None:
            _say(context, self, "Choose a drawn hose, cable or chain in the list first", "WARNING")
            return {"CANCELLED"}
        if ob is None:
            _say(context, self, "First click the simplified CAD part in the 3D view, then press this", "WARNING")
            return {"CANCELLED"}
        try:
            parts = drawn.replace(context.scene, item, ob)
        except drawn.DrawError as exc:
            _say(context, self, str(exc), "WARNING")
            return {"CANCELLED"}
        _say(context, self, f"'{_name(ob)}'" + (f" and {plural(len(parts) - 1, 'more link')}" if len(parts) > 1
                                                else "") + f" hidden for good: '{item.name}' takes its place")
        return {"FINISHED"}


class FRESING_OT_drawn_unreplace(bpy.types.Operator):
    """Shows the CAD parts this drawn hose, cable or chain replaces again (they are no longer hidden for good). The
    drawn one stays"""

    bl_idname = "fresing.drawn_unreplace"
    bl_label = "Show the CAD part again"
    bl_options = {"REGISTER", "UNDO"}

    target: EnumProperty(name="List", default="FLEX", options={"SKIP_SAVE"},
                         items=[("FLEX", "Hoses and drag chains", ""), ("CABLE", "Cables", "")],
                         description="Which list's chosen item")

    @classmethod
    def poll(cls, context):
        return any(it is not None and len(it.replaces) for it in (_drawn_item(context, "FLEX"),
                                                                    _drawn_item(context, "CABLE")))

    def execute(self, context):
        item = _drawn_item(context, self.target)
        if item is None or not len(item.replaces):
            return {"CANCELLED"}
        n = drawn.unreplace(context.scene, item)
        _say(context, self, f"{plural(n, 'CAD part')} shown again")
        return {"FINISHED"}


class FRESING_OT_flex_flip_bend(bpy.types.Operator):
    """Puts the drawn drag chain's bend on the other side: the fixed run then runs the other way along the travel.
    Use it when the chain rolls away from where it should"""

    bl_idname = "fresing.flex_flip_bend"
    bl_label = "Flip bend"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        it = _drawn_item(context, "FLEX")
        return it is not None and it.kind == "CHAIN"

    def execute(self, context):
        item = _drawn_item(context, "FLEX")
        flex.flip_bend(context.scene, item)
        _say(context, self, f"Drag chain '{item.name}': the bend is on the other side now")
        return {"FINISHED"}


CLASSES = (FRESING_OT_flex_draw, FRESING_OT_cable_draw, FRESING_OT_cable_draw_other_side, FRESING_OT_drawn_replace, FRESING_OT_drawn_unreplace,
           FRESING_OT_flex_flip_bend)
