"""The Workshop tab's tools in the Surroundings maker's view and the page's buttons (task 0620b; DESIGN §5 of prep
P0620). The page (0620c) draws these buttons by their ids.

**The tools** are click tools in the maker window's view (0619's ``ops_maker_plan._ViewTool``: ``floor_at`` gives the
floor point and the metres a pixel spans, so a snap radius of ``SNAP_PX`` pixels is the same on the screen at every
zoom). The view's navigation passes through; a click outside the view (on the page) passes too. What to do next and
where a click would land stand on the help line (``maker_window.say``); what is drawn is ``maker_workshop_draw``'s.

| Tool | Id | Clicks |
| --- | --- | --- |
| Draw walls | ``fresing.ws_draw`` | corners, snapped; back on the first point closes; a corner or a wall of the workshop ends the chain; Enter ends; Backspace = the last point back; Ctrl = no snaps; Esc drops the chain (a second Esc stops) |
| Pick | ``fresing.ws_pick`` | a click picks a corner / opening / wall / column / crane (task 0623c: inside a runway's area) / room (the page shows its settings); press on a corner and drag it; Delete removes the picked item |
| Move corner | ``fresing.ws_corner`` | the picked corner follows the mouse, a click puts it down |
| Add opening | ``fresing.ws_opening`` | the kind from the page (``maker.opening_kind``); a click on a wall; its middle on whole 0.1 m or the wall's middle |
| Add column | ``fresing.ws_column`` | a click (snapped to the plan's lines – a column grid's crossings) |

**Undo** (CLAUDE.md section 8, task 0565): the tools change the project on their own clicks and let Ctrl+Z through,
so each pushes an undo step after every finished change (``ops_panels.undo_step``) and has no ``UNDO`` flag. While a
chain is half drawn or a corner is being dragged, Ctrl+Z is swallowed (Backspace / Esc instead); when nothing is
pending it passes to Blender and the tool reads the workshop again.

**A corner dragged on a big model** (DESIGN §4): with fewer than ``LIVE_LIMIT`` objects in the file the walls are
made again while the mouse moves; above it the view draws the walls' outlines and they are made once, at the release
(a change costs ~0.25 s with 25,000 objects). The workshop's cranes (task 0623c) stand still while the walls follow
the mouse (``maker_cranes.HOLD``: a crane remake costs 0.1–0.3 s) and follow once at the release, before its undo
step is pushed (DESIGN R5 of prep P0623).

**The page's buttons:** Walls from layer ▾ (replace the workshop or add them – asked when it has walls), Doors from
layer ▾, Rebuild all, Remove the workshop, Remove (the picked item), and (task 0623c) *Lift and move* on the picked
crane (``fresing.ws_crane_lead``).
"""

from __future__ import annotations

import math
import time

import bpy
from bpy.props import EnumProperty

from ..core import units
from ..core import workshop as W
from ..core import workshop_draw as D
from ..core import workshop_trace as T
from . import maker_far, maker_plan, maker_window, maker_workshop
from . import maker_workshop_draw as DR
from .ops_maker_plan import _ViewTool

SNAP_PX = 12                     # a corner, a line's end … this near the mouse catches it (pixels)
LIVE_LIMIT = 5000                # objects in the file: below, a dragged corner's walls are made while the mouse moves
TIMES: dict = {"drag_steps": []}  # the last drag's steps (s) – tests and the PC check read them
UNDO_KEYS = {"Z", "Y"}


def _show(value: float, kind: str = "distance") -> str:
    try:
        return units.show(value, kind)
    except Exception:  # noqa: BLE001
        return f"{value:.2f} m"


def _undo_key(event) -> bool:
    return event.type in UNDO_KEYS and (event.ctrl or event.oskey) and event.value == "PRESS"


def _push(message: str) -> None:
    from . import ops_panels
    ops_panels.undo_step(message)


def _segments(scene) -> list:
    return maker_plan.floor_lines(scene) if maker_plan.has_plan(scene) else []


class _WsTool(_ViewTool):
    """A Workshop click tool: the maker window's view, the plan optional, the drawing held while it runs."""

    WHO = ""

    def start_tool(self, context) -> set:
        win = maker_window.window_of(context) or maker_window.window()
        area = maker_window.area_of(win)
        if area is None:
            self.report({"INFO"}, "Open the Surroundings maker first (Fresing > Surroundings maker…)")
            return {"CANCELLED"}
        why = maker_workshop.error(context.scene)
        if why:
            self.report({"ERROR"}, why)
            return {"CANCELLED"}
        self._area = area
        DR.hold(self.WHO)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def end(self, context, result: str = "CANCELLED") -> set:
        DR.release(self.WHO)
        maker_window.done()
        return {result}

    def gone(self) -> bool:
        """The maker window was closed (or the project changed under the tool)."""
        try:
            return maker_window.window() is None or not self._area.spaces
        except ReferenceError:
            return True

    def radius(self, f) -> float:
        return SNAP_PX * f[2]

    def began(self):
        """The point (x, y) the drag or the drawing under way began at, None = nothing is under way."""
        return None

    def level(self, scene) -> float | None:
        """Task 0834c: a drag or a drawing stays on the floor it began on; before it, the floor under the mouse."""
        from . import machine_floor as MF
        p = self.began()
        on = None if p is None else MF.level_at(scene, p[0], p[1], MF.NEAR) or 0.0
        DR.DRAW["level"] = on
        return on

    def on_wall(self, context, event):
        """Task 0700 (0664 row 13): the point a click on a wall's FACE means – the floor point under where the ray
        meets the wall – as ``floor`` gives it, or None when the ray meets no wall first. In a view turned to see the
        walls, the floor behind a clicked wall lies metres from it (the click "did nothing")."""
        try:
            return wall_hit(context, event, self._area)
        except (ReferenceError, RuntimeError, AttributeError):
            return None


def wall_hit(context, event, area):
    """(x, y, px → m) on the floor under the point where the mouse's ray first meets a workshop wall, or None (it
    meets no wall). Only the walls are tried (a few small meshes): a roof or a machine in front does not hide them."""
    from bpy_extras.view3d_utils import region_2d_to_origin_3d, region_2d_to_vector_3d
    region = maker_window.view_region(area)
    if region is None:
        return None
    x, y = event.mouse_x - region.x, event.mouse_y - region.y
    if not (0 <= x < region.width and 0 <= y < region.height):
        return None
    rv = area.spaces.active.region_3d
    o = region_2d_to_origin_3d(region, rv, (x, y))
    d = region_2d_to_vector_3d(region, rv, (x, y))
    dg = context.evaluated_depsgraph_get()
    best = None
    for name, ob in maker_workshop.objects(context.scene).items():      # the walls only: a few small meshes, never
        far = name.startswith(maker_far.NAME)                           # the whole scene at every mouse move
        if not (far or name.startswith("wall ")) or ob.type != "MESH":  # (task 0820c: a building that is one object)
            continue
        inv = ob.matrix_world.inverted_safe()
        lo = inv @ o
        ld = (inv.to_3x3() @ d).normalized()
        if far:
            got = maker_far.ray_to_wall(ob, lo, ld)
            ok, hit = got is not None, got[0] if got else None
        else:
            ok, hit, _n, _i = ob.evaluated_get(dg).ray_cast(lo, ld)
        if ok:
            w = ob.matrix_world @ hit
            dist = (w - o).length
            if best is None or dist < best[0]:
                best = (dist, w)
    if best is None:
        return None
    dist, loc = best
    o2 = region_2d_to_origin_3d(region, rv, (x + 1, y))
    d2 = region_2d_to_vector_3d(region, rv, (x + 1, y))
    px = ((o2 + d2 * dist) - (o + d * dist)).length
    return loc.x, loc.y, max(px, 1e-6)


# ------------------------------------------------------------------------------------------------------ Draw walls

class FRESING_OT_ws_draw(_WsTool, bpy.types.Operator):
    """Draws walls over the plan: click the corners one after the other – they catch on the plan's lines, their
    ends and crossings, and on the workshop's own corners and walls. Click the first point again to close a room;
    a click on a corner or a wall ends the wall there (a T-joint). Enter ends, Backspace takes the last point back,
    hold Ctrl for no catching. Esc stops"""

    bl_idname = "fresing.ws_draw"
    bl_label = "Draw walls"
    bl_options = set()                       # no UNDO: every finished chain pushes its own step (task 0565)
    WHO = "draw"
    WORDS = ("Click the wall's corners · the first point again closes a room · Enter ends · Backspace: back · "
             "Ctrl: no catching · Esc stops")

    def invoke(self, context, event):
        self._chain = None
        self._text = None
        self._made = 0
        self._fresh(context.scene)
        maker_window.say(self.WORDS)
        return self.start_tool(context)

    def began(self):
        return self._chain.clicks[0].point if self._chain is not None and self._chain.clicks else None

    def _fresh(self, scene) -> None:
        """A new chain on a copy of the stored workshop (or on a new one)."""
        mk = maker_workshop.state(scene)
        ws = maker_workshop.copy(scene) if maker_workshop.get(scene) is not None else W.Workshop(name="Workshop")
        self._chain = D.Chain(ws, _segments(scene), thickness=mk.thickness, side=mk.side.lower())
        self._snapper = self._chain.snapper
        self._text = mk.workshop
        DR.DRAW.update(chain=[], clicks=[], closed=False)

    def _settings(self, scene) -> None:
        mk = maker_workshop.state(scene)
        self._chain.thickness = mk.thickness
        self._chain.side = mk.side.lower()
        DR.DRAW["thickness"] = mk.thickness

    def _preview(self, p=None, r=0.2) -> None:
        ch = self._chain
        try:
            DR.DRAW["chain"] = ch.preview(p, r)
        except W.WorkshopError:
            DR.DRAW["chain"] = [c.point for c in ch.clicks]
        DR.DRAW["clicks"] = [c.point for c in ch.clicks]
        DR.DRAW["closed"] = ch.closed

    def _apply(self, context) -> None:
        scene = context.scene
        try:
            made = maker_workshop.apply_chain(scene, self._chain)
        except W.WorkshopError as e:
            maker_window.say(str(e) + " · Esc stops", bad=True)
            self._fresh(scene)
            return
        self._made += len(made)
        _push("Draw walls")
        self._fresh(scene)
        line = maker_workshop.problem_line(scene)
        maker_window.say(f"{len(made)} {'wall' if len(made) == 1 else 'walls'} drawn"
                         + (f" · {line}" if line else "") + " · click to start the next wall · Esc stops")

    def modal(self, context, event):
        scene = context.scene
        if self.gone():
            return self.end(context)
        ch = self._chain
        if not ch.clicks and maker_workshop.state(scene).workshop != self._text:
            if maker_workshop.error(scene):                 # (an undo to a project whose text cannot be read)
                return self.end(context)
            self._fresh(scene)                                # an undo / a change on the page: read it again
            ch = self._chain
        if self.passes(event):
            return {"PASS_THROUGH"}
        if _undo_key(event):
            if ch.clicks:
                maker_window.say("Backspace takes the last point back; Esc drops this wall · " + self.WORDS)
                return {"RUNNING_MODAL"}
            self._text = None                                 # read the workshop again at the next event
            return {"PASS_THROUGH"}
        if self.stops(event):
            if ch.clicks:
                self._fresh(scene)
                maker_window.say("The wall was dropped · " + self.WORDS)
                return {"RUNNING_MODAL"}
            return self.end(context, "FINISHED" if self._made else "CANCELLED")
        self._settings(scene)
        if event.type == "BACK_SPACE" and event.value == "PRESS":
            ch.back()
            self._preview()
            maker_window.say(self.WORDS)
            return {"RUNNING_MODAL"}
        if event.type in {"RET", "NUMPAD_ENTER"} and event.value == "PRESS":
            if len(ch.clicks) >= 2:
                self._apply(context)
            else:
                maker_window.say("A wall needs two points · " + self.WORDS, bad=bool(ch.clicks))
            return {"RUNNING_MODAL"}
        if event.type not in {"MOUSEMOVE", "LEFTMOUSE", "LEFT_CTRL", "RIGHT_CTRL"}:
            return {"RUNNING_MODAL"}
        f = self.floor(context, event)
        if f is None:
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" else {"RUNNING_MODAL"}
        p, r = f[:2], self.radius(f)
        ch.snapper = D.NO_SNAP if event.ctrl else self._snapper
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            res = ch.click(p, r)
            if res.startswith("refused"):
                maker_window.say(res.split(": ", 1)[-1].capitalize() + " · " + self.WORDS,
                                 ch.clicks[-1].point if ch.clicks else None, p, bad=True)
                return {"RUNNING_MODAL"}
            if res in ("closed", "ended"):
                self._preview()
                self._apply(context)
                return {"RUNNING_MODAL"}
        s = ch.hover(p, r)
        self._preview(p, r)
        last = ch.clicks[-1].point if ch.clicks else None
        label = _show(math.dist(last, s.point)) if last is not None else ""
        words = "Closes the room" if s.kind == "close" else T.SNAP_WORDS.get(s.kind, "")
        maker_window.say(self.WORDS, last, s.point, words or "none", label)
        return {"RUNNING_MODAL"}


# ------------------------------------------------------------------------------- Pick, drag a corner, Move corner

class _Drag:
    """A corner being moved: the walls made again as the mouse moves (a small file) or drawn as outlines and made
    once at the end (a big one)."""

    def __init__(self, scene, nid: str):
        self.scene = scene
        self.nid = nid
        ws = maker_workshop.get(scene)
        self.core = D.CornerDrag(ws, nid, _segments(scene))
        self.start = self.core.start
        self.at = self.start
        self.live = len(bpy.data.objects) < LIVE_LIMIT
        self.moved = False
        self.held = False
        if self.live:                                         # task 0623c: the cranes follow at the release
            from . import maker_cranes
            from . import maker_site
            maker_site.hold(scene)                            # task 0834c: which buildings hold a machine now
            maker_cranes.HOLD[0] += 1
            self.held = True
        TIMES["drag_steps"] = []
        TIMES["live"] = self.live
        self.objs = _objs(scene) if self.live else None

    def move(self, p, radius: float, snap: bool = True) -> T.Snap:
        s = self.core.at(p, radius, snap)
        q = (float(s.point[0]), float(s.point[1]))
        if q == self.at:
            return s
        t0 = time.perf_counter()
        if self.live:
            maker_workshop.move_corner(self.scene, self.nid, *q)
        else:
            DR.DRAW["outline"] = self.core.outline(q)
        TIMES["drag_steps"].append(time.perf_counter() - t0)
        self.at = q
        self.moved = self.at != self.start
        return s

    def _let_go(self) -> None:
        """The cranes' hold taken down: they follow the corner now (once), inside this change's undo step."""
        if not self.held:
            return
        self.held = False
        from . import maker_cranes
        t0 = time.perf_counter()
        TIMES["cranes"] = maker_cranes.release(self.scene)
        TIMES["cranes_s"] = time.perf_counter() - t0
        from . import maker_site                                  # task 0630b: the ground under the building too
        maker_site.release(self.scene)

    def _came_or_went(self) -> None:
        """Task 0700 (review 0666 A 12): the walls are back where they were, but a live drag that passed a place where
        parts appear or go removed objects and made new ones after the last undo step – memory no longer is that step
        (CLAUDE.md 8, task 0565). One step is pushed then, so Ctrl+Z reads what is really there."""
        if self.objs is not None and _objs(self.scene) != self.objs:
            _push("Corner put back")
            TIMES["put_back_step"] = True

    def commit(self) -> bool:
        """Put it down: True when the workshop changed (one undo step is pushed)."""
        DR.DRAW["outline"] = []
        TIMES["put_back_step"] = False
        try:
            if not self.moved:
                if self.live and self.at != self.start:
                    maker_workshop.move_corner(self.scene, self.nid, *self.start)
                self._came_or_went()
                return False
            if not self.live:
                t0 = time.perf_counter()
                maker_workshop.move_corner(self.scene, self.nid, *self.at)
                TIMES["release_s"] = time.perf_counter() - t0
        finally:
            self._let_go()
        _push("Move corner")
        return True

    def cancel(self) -> None:
        DR.DRAW["outline"] = []
        TIMES["put_back_step"] = False
        try:
            if self.live and self.at != self.start:
                maker_workshop.move_corner(self.scene, self.nid, *self.start)
        finally:
            self._let_go()
        self.at = self.start
        self.moved = False
        self._came_or_went()


def _objs(scene) -> tuple:
    """What tells that objects were made or removed: the workshop's count of them (an address can be used again), the
    file's objects and meshes (a door's), and the parts' objects and meshes by their addresses."""
    obs = maker_workshop.objects(scene)
    return (maker_workshop.MADE_OR_DROPPED[0], len(bpy.data.objects), len(bpy.data.meshes),
            frozenset((n, ob.as_pointer(), ob.data.as_pointer() if ob.data is not None else 0)
                      for n, ob in obs.items()))


def _pick(scene, p, radius: float) -> str:
    ws = maker_workshop.get(scene)
    if ws is None:
        return ""
    kind, ident = D.pick(ws, p, radius)
    if kind in ("", "room"):
        for c in ws.columns:                                  # single columns (the core's pick leaves them out)
            try:
                if math.hypot(c.x - p[0], c.y - p[1]) <= radius + 0.3:
                    kind, ident = "column", c.id
                    break
            except TypeError:
                continue
    if kind in ("", "room") and ws.cranes:                    # task 0623c: inside a runway's area = its crane
        from . import maker_cranes
        cid = maker_cranes.at_point(scene, p)
        if cid:
            kind, ident = maker_cranes.PICK, cid
    st = maker_workshop.state(scene)
    text = f"{kind} {ident}" if kind else ""
    if st.pick != text:
        st.pick = text
    return text


def _picked_words(scene) -> str:
    from . import maker_cranes
    cid, q = maker_cranes.picked(scene)
    if cid:
        if q is None:
            return "Nothing picked"
        try:
            name = q.crane.name
            if q.made and q.crane.kind != "BRIDGE":              # task 0626b
                if q.crane.kind == "MONORAIL":                   # task 0831b
                    return f"\"{name}\": {q.crane.capacity_t:g} t, track {_show(q.crane.length)}"
                size = f"span {_show(q.crane.span)}" if not q.crane.kind.startswith("JIB") else f"reach {_show(q.crane.reach)}"
                return f"\"{name}\": {q.crane.capacity_t:g} t, {size}"
            return (f"The crane \"{name}\": {q.crane.capacity_t:g} t, span {_show(q.crane.span)}, "
                    f"rail {_show(q.crane.rail_z)}" if q.made else f"The crane \"{name}\" (cannot stand there now)")
        except (AttributeError, TypeError, ValueError):
            return "A crane"
    kind, ident, item = maker_workshop.picked(scene)
    if item is None:
        return "Nothing picked"
    ws = maker_workshop.get(scene)
    if kind == "wall":
        return f"The wall from {item.a} to {item.b}: {_show(ws.length(ident))} long, {_show(item.thickness, 'size')} thick"
    if kind == "room":
        return f"The room \"{item.name or ident}\""
    if kind == "opening":
        return f"{W.OPENINGS.get(item.kind, W.OPENINGS['door']).words}, {_show(item.width, 'size')} wide"
    if kind == "corner":
        return f"The corner {ident}"
    return f"A column ({item.section or 'by size'})"


class FRESING_OT_ws_pick(_WsTool, bpy.types.Operator):
    """Picks what you click in the view – a corner, a wall, a door or window, a column or a room – so the page shows
    its settings. Press on a corner and drag it to move it (the walls follow), or on a jib or gantry crane; Delete removes the picked item.
    Esc stops"""

    bl_idname = "fresing.ws_pick"
    bl_label = "Pick"
    bl_options = set()                       # no UNDO: a moved corner pushes its own step (task 0565)
    WHO = "pick"
    WORDS = ("Click a corner, wall, door, column, crane or room to pick it · drag a corner, a jib or a gantry crane to"
             " move it, a wall or room to move the building · Delete removes · Esc")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and maker_workshop.has_workshop(context.scene)

    def began(self):
        return self._crane[0].grab if self._crane is not None else self._drag.start if self._drag is not None else None

    def _crane_event(self, context, event) -> set:
        """Task 0626b: one event while a jib or gantry crane is held – outlines while it moves, made once at the release."""
        scene, (job, moved) = context.scene, self._crane
        words = ""
        if self.stops(event) or _undo_key(event):
            words = "The crane is back"
        elif event.type == "LEFTMOUSE" and event.value == "RELEASE":
            words = _picked_words(scene)
            if moved:
                try:
                    if job.put():
                        _push("Move crane")
                        words = "The crane was moved" + (f": {job.words}" if job.words else "")
                    else:
                        words = "The crane is back"
                except W.WorkshopError as e:
                    words = str(e)
        elif event.type == "MOUSEMOVE":
            f = self.floor(context, event)
            if f is not None and (moved or math.dist(f[:2], job.grab) > 4.0 * f[2]):
                self._crane[1] = True
                p = (self.on_wall(context, event) or f) if job.e["kind"] == "JIB_WALL" else f
                try:
                    caught = job.to(p[:2], self.radius(f), not event.ctrl)
                except W.WorkshopError as e:
                    caught, job.words = "none", str(e)
                DR.DRAW["mezz"] = job.outlines
                maker_window.say((job.words + " · " if job.words else "") + "Release to put the crane down · Ctrl: no "
                                 "catching · Esc puts it back", job.grab, p[:2], T.SNAP_WORDS.get(caught, "") or "none",
                                 _show(math.dist(job.grab, p[:2])))
            return {"RUNNING_MODAL"}
        else:
            return {"RUNNING_MODAL"}
        self._crane = None
        DR.DRAW["mezz"] = []
        maker_window.say(words + " · " + self.WORDS)
        return {"RUNNING_MODAL"}

    def invoke(self, context, event):
        self._drag = None
        self._crane = None                   # task 0626b: a jib or gantry crane held: [its Move, has it moved]
        self._hold = None                    # task 0630b: the whole building, taken hold of by a wall or room
        maker_window.say(self.WORDS)
        return self.start_tool(context)

    def _whole(self, context, event) -> set:
        """Task 0630b: one event while a building is held (``maker_site_view.Hold``): its light form follows the
        mouse, the walls are made once at the release; a press without a move was the pick."""
        from . import maker_site_view as V
        got = self._hold.event(self, context, event, self._area)
        if got == "pass":
            return {"PASS_THROUGH"}
        if got == "run":
            return {"RUNNING_MODAL"}
        words = {"put": f"The {self._hold.name} was moved", "back": "The building is back",
                 "click": _picked_words(context.scene)}.get(got, "")
        self._hold = None
        V.clear()
        if words:
            maker_window.say(words + " · " + self.WORDS)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        scene = context.scene
        if self._crane is not None:
            if self.gone() or not maker_workshop.has_workshop(scene):
                DR.DRAW["mezz"] = []
                return self.end(context)
            return self._crane_event(context, event)
        if self._hold is not None:
            if self.gone():
                from . import maker_site_view as V
                V.stop_timer(self)
                V.clear()
                return self.end(context)
            return self._whole(context, event)
        if self.gone() or not maker_workshop.has_workshop(scene):
            if self._drag is not None:
                self._drag.cancel()
            return self.end(context)
        if self.passes(event):
            return {"PASS_THROUGH"}
        if _undo_key(event):
            return {"RUNNING_MODAL"} if self._drag is not None else {"PASS_THROUGH"}
        if self.stops(event):
            if self._drag is not None:
                self._drag.cancel()
                self._drag = None
                maker_window.say("The corner is back · " + self.WORDS)
                return {"RUNNING_MODAL"}
            return self.end(context, "FINISHED")
        if event.type in {"DEL", "X"} and event.value == "PRESS" and self._drag is None:
            f = self.floor(context, event)
            if f is None:
                return {"PASS_THROUGH"}
            try:
                text = maker_workshop.remove_picked(scene)
            except W.WorkshopError as e:
                maker_window.say(str(e) + " · Esc stops", bad=True)
                return {"RUNNING_MODAL"}
            if text:
                _push("Remove")
                maker_window.say(text + " · " + self.WORDS)
            return {"RUNNING_MODAL"}
        if event.type not in {"MOUSEMOVE", "LEFTMOUSE"}:
            return {"RUNNING_MODAL"}
        f = self.floor(context, event)
        if f is None:
            if self._drag is not None and event.type == "LEFTMOUSE" and event.value == "RELEASE":
                self._drag.commit()
                self._drag = None
            return {"PASS_THROUGH"} if self._drag is None else {"RUNNING_MODAL"}
        p, r = f[:2], self.radius(f)
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            text = _pick(scene, p, r)
            DR.redraw()
            if text.startswith("corner "):
                try:
                    self._drag = _Drag(scene, text.split(" ", 1)[1])
                except W.WorkshopError:
                    self._drag = None
            elif text.startswith("crane "):                          # task 0626b: one with a place of its own
                from .ops_maker_crane_place import Move
                try:
                    self._crane = [Move(scene, text.split(" ", 1)[1].partition(".")[0], p), False]
                except (W.WorkshopError, StopIteration):
                    self._crane = None
            elif text.split(" ", 1)[0] in ("wall", "room", ""):     # task 0630b: the whole building
                from . import maker_site_view as V
                self._hold = V.hold_at(scene, event, self._area)
                V.STATE["hold"] = self._hold
            maker_window.say(_picked_words(scene) + " · " + self.WORDS)
            return {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            if self._drag is not None:
                try:
                    moved = self._drag.commit()
                except W.WorkshopError as e:
                    self._drag.cancel()
                    maker_window.say(str(e) + " · Esc stops", bad=True)
                    moved = False
                self._drag = None
                if moved:
                    maker_window.say("The corner was moved · " + self.WORDS)
            return {"RUNNING_MODAL"}
        if self._drag is not None:
            try:
                s = self._drag.move(p, r, snap=not event.ctrl)
            except W.WorkshopError as e:
                maker_window.say(str(e), bad=True)
                return {"RUNNING_MODAL"}
            maker_window.say("Release to put the corner down · Ctrl: no catching · Esc puts it back",
                             self._drag.start, s.point, T.SNAP_WORDS.get(s.kind, "") or "none",
                             _show(math.dist(self._drag.start, s.point)))
        return {"RUNNING_MODAL"}


class FRESING_OT_ws_corner(_WsTool, bpy.types.Operator):
    """Moves the picked corner: it follows the mouse – catching on the plan's lines and the other corners and walls –
    and its walls follow it; click to put it down. Hold Ctrl for no catching. Esc puts it back"""

    bl_idname = "fresing.ws_corner"
    bl_label = "Move corner"
    bl_options = set()
    WHO = "corner"
    WORDS = "Move the mouse: the corner follows · click to put it down · Ctrl: no catching · Esc puts it back"

    @classmethod
    def poll(cls, context):
        return context.scene is not None and maker_workshop.state(context.scene).pick.startswith("corner ") \
            and maker_workshop.picked(context.scene)[2] is not None

    def began(self):
        return self._drag.start if self._drag is not None else None

    def invoke(self, context, event):
        nid = maker_workshop.state(context.scene).pick.split(" ", 1)[1]
        try:
            self._drag = _Drag(context.scene, nid)
        except W.WorkshopError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        maker_window.say(self.WORDS)
        return self.start_tool(context)

    def modal(self, context, event):
        if self.gone():
            self._drag.cancel()
            return self.end(context)
        if self.passes(event):
            return {"PASS_THROUGH"}
        if _undo_key(event):
            return {"RUNNING_MODAL"}
        if self.stops(event):
            self._drag.cancel()
            return self.end(context)
        if event.type not in {"MOUSEMOVE", "LEFTMOUSE"}:
            return {"RUNNING_MODAL"}
        f = self.floor(context, event)
        if f is None:
            return {"RUNNING_MODAL"}
        try:
            s = self._drag.move(f[:2], self.radius(f), snap=not event.ctrl)
            if event.type == "LEFTMOUSE" and event.value == "PRESS":
                self._drag.commit()
                return self.end(context, "FINISHED")
        except W.WorkshopError as e:
            self._drag.cancel()
            maker_window.say(str(e), bad=True)
            return {"RUNNING_MODAL"}
        maker_window.say(self.WORDS, self._drag.start, s.point, T.SNAP_WORDS.get(s.kind, "") or "none",
                         _show(math.dist(self._drag.start, s.point)))
        return {"RUNNING_MODAL"}


# ------------------------------------------------------------------------------------------- Add opening, column

class FRESING_OT_ws_opening(_WsTool, bpy.types.Operator):
    """Adds a door or a window where you click on a wall – the kind picked on the page. Its middle lands on whole
    0.1 m along the wall, or on the wall's middle; it has the usual size of its kind, which you can change on the
    page. Esc stops"""

    bl_idname = "fresing.ws_opening"
    bl_label = "Add opening"
    bl_options = set()
    WHO = "opening"

    @classmethod
    def poll(cls, context):
        return context.scene is not None and maker_workshop.has_workshop(context.scene)

    def words(self, scene) -> str:
        kind = maker_workshop.state(scene).opening_kind.lower()
        return f"Click on a wall to add a {W.OPENINGS[kind].words.lower()} · Esc stops"

    def invoke(self, context, event):
        if maker_workshop.get(context.scene) is None:
            self.report({"INFO"}, "Draw the walls first")
            return {"CANCELLED"}
        maker_window.say(self.words(context.scene))
        self._key = None
        self._heights = {}
        return self.start_tool(context)

    def _place(self, scene, p, r):
        ws = maker_workshop.get(scene)
        if ws is None:
            return None
        key = maker_workshop.state(scene).workshop
        if self._key != key:
            self._key, self._heights = key, D._heights(ws)
        return D.opening_place(ws, p, r, maker_workshop.state(scene).opening_kind.lower(), self._heights)

    def modal(self, context, event):
        scene = context.scene
        if self.gone() or maker_workshop.get(scene) is None:
            return self.end(context)
        if self.passes(event):
            return {"PASS_THROUGH"}
        if _undo_key(event):
            return {"PASS_THROUGH"}
        if self.stops(event):
            return self.end(context, "FINISHED")
        if event.type not in {"MOUSEMOVE", "LEFTMOUSE"}:
            return {"RUNNING_MODAL"}
        f = self.on_wall(context, event) or self.floor(context, event)
        if f is None:
            DR.DRAW["opening"] = None
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" else {"RUNNING_MODAL"}
        pl = self._place(scene, f[:2], self.radius(f))
        if pl is None:
            DR.DRAW["opening"] = None
            maker_window.say(self.words(scene), None, f[:2], "none")
            return {"RUNNING_MODAL"}
        DR.DRAW["opening"] = (pl.span, pl.thickness, bool(pl.why))
        ws = maker_workshop.get(scene)
        edge = pl.at - pl.width / 2
        label = f"{_show(edge)} from the corner {ws.wall(pl.wall).a}"
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            why = D.refusal(ws, pl, _show)
            if why:
                DR.DRAW["opening"] = (pl.span, pl.thickness, True)
                maker_window.say(why + " · Esc stops", None, pl.span[1], "none", label, bad=True)
                return {"RUNNING_MODAL"}
            try:
                oid = maker_workshop.add_opening(scene, pl.wall, pl.at, pl.kind, **pl.settings())
            except W.WorkshopError as e:
                maker_window.say(str(e) + " · Esc stops", bad=True)
                return {"RUNNING_MODAL"}
            st = maker_workshop.state(scene)
            st.pick = f"opening {oid}"
            _push("Add opening")
            maker_window.say(f"{W.OPENINGS[pl.kind].words} added · " + self.words(scene))
            return {"RUNNING_MODAL"}
        maker_window.say(self.words(scene), None, ((pl.span[0][0] + pl.span[1][0]) / 2,
                                                    (pl.span[0][1] + pl.span[1][1]) / 2),
                         "none", label, bad=bool(pl.why))
        return {"RUNNING_MODAL"}


class FRESING_OT_ws_column(_WsTool, bpy.types.Operator):
    """Adds a single steel column where you click – it catches on the plan's lines and their crossings (a column
    grid), and on the workshop's corners. Its section and height follow the room it stands in; change them on the
    page. Esc stops"""

    bl_idname = "fresing.ws_column"
    bl_label = "Add column"
    bl_options = set()
    WHO = "column"
    WORDS = "Click where the column stands · Ctrl: no catching · Esc stops"

    @classmethod
    def poll(cls, context):
        return context.scene is not None and maker_workshop.has_workshop(context.scene)

    def invoke(self, context, event):
        if maker_workshop.get(context.scene) is None:
            self.report({"INFO"}, "Draw the walls first")
            return {"CANCELLED"}
        self._key = None
        self._snapper = None
        maker_window.say(self.WORDS)
        return self.start_tool(context)

    def modal(self, context, event):
        scene = context.scene
        ws = maker_workshop.get(scene)
        if self.gone() or ws is None:
            return self.end(context)
        if self.passes(event):
            return {"PASS_THROUGH"}
        if _undo_key(event):
            return {"PASS_THROUGH"}
        if self.stops(event):
            return self.end(context, "FINISHED")
        if event.type not in {"MOUSEMOVE", "LEFTMOUSE"}:
            return {"RUNNING_MODAL"}
        f = self.floor(context, event)
        if f is None:
            DR.DRAW["point"] = None
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" else {"RUNNING_MODAL"}
        key = maker_workshop.state(scene).workshop
        if self._key != key:
            self._key, self._snapper = key, T.Snapper(_segments(scene), ws)
        s = (D.NO_SNAP if event.ctrl else self._snapper).snap(f[:2], self.radius(f),
                                                               kinds={"corner", "end", "crossing", "middle", "line"})
        DR.DRAW["point"] = s.point
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            try:
                cid = maker_workshop.add_column(scene, *s.point)
            except W.WorkshopError as e:
                maker_window.say(str(e) + " · Esc stops", bad=True)
                return {"RUNNING_MODAL"}
            maker_workshop.state(scene).pick = f"column {cid}"
            _push("Add column")
            maker_window.say("Column added · " + self.WORDS)
            return {"RUNNING_MODAL"}
        maker_window.say(self.WORDS, None, s.point, T.SNAP_WORDS.get(s.kind, "") or "none")
        return {"RUNNING_MODAL"}


# ----------------------------------------------------------------------------------------------- the page's buttons

_LAYER_ITEMS: list = []          # (Blender needs the dynamic items kept)


def _layers(self, context):
    _LAYER_ITEMS.clear()
    scene = getattr(context, "scene", None)
    try:
        p = maker_plan.state(scene) if scene is not None else None
        if p is not None and maker_plan.has_plan(scene) and p.kind == "DXF":
            for ly in p.layers:
                if ly.use:
                    _LAYER_ITEMS.append((ly.name, ly.name, f"{ly.count} lines on the layer {ly.name}"))
    except (AttributeError, ReferenceError):
        pass
    if not _LAYER_ITEMS:
        _LAYER_ITEMS.append(("", "(no layers)", "Load a DXF plan first; its shown layers are listed here"))
    return _LAYER_ITEMS


def _likely(items: list, word: str) -> str:
    """The layer a name says is meant (WALL, DOOR …), else the first."""
    for ident, _n, _d in items:
        if word in ident.upper():
            return ident
    return items[0][0] if items else ""


def _dxf_layers(context) -> bool:
    scene = context.scene
    return scene is not None and maker_plan.has_plan(scene) and maker_plan.state(scene).kind == "DXF"


class FRESING_OT_ws_from_layer(bpy.types.Operator):
    """Makes the walls from a layer of the DXF plan: pairs of parallel lines become walls on their middle line, gaps
    in them doors. When the workshop has walls already, you choose: replace them, or add these to them"""

    bl_idname = "fresing.ws_from_layer"
    bl_label = "Walls from layer"
    bl_options = {"REGISTER", "UNDO"}

    layer: EnumProperty(name="Layer", items=_layers, options={"SKIP_SAVE"},
                        description="The DXF plan's layer the walls are drawn on")
    how: EnumProperty(
        name="How", default="ASK", options={"SKIP_SAVE", "HIDDEN"},
        items=[("ASK", "Ask", "Ask when the workshop has walls"),
               ("REPLACE", "Replace the workshop", "The walls of this layer become the workshop"),
               ("ADD", "Add them", "The walls of this layer are added to the workshop")])

    @classmethod
    def poll(cls, context):
        return _dxf_layers(context)

    def invoke(self, context, event):
        if not self.properties.is_property_set("layer"):
            items = _layers(self, context)
            self.layer = _likely(items, "WALL")
        ws = maker_workshop.get(context.scene)
        if self.how == "ASK" and ws is not None and ws.walls:
            layer = self.layer

            def menu(m, _context):
                col = m.layout.column()
                for how, text, icon in (("REPLACE", "Replace the workshop's walls", "FILE_REFRESH"),
                                        ("ADD", "Add them to it", "ADD")):
                    op = col.operator(FRESING_OT_ws_from_layer.bl_idname, text=text, icon=icon)
                    op.layer = layer
                    op.how = how
            context.window_manager.popup_menu(menu, title=f"Walls from {layer}: the workshop has walls")
            return {"CANCELLED"}
        return self.execute(context)

    def execute(self, context):
        if not self.layer:
            self.report({"INFO"}, "Load a DXF plan first")
            return {"CANCELLED"}
        try:
            text = maker_workshop.from_layer(context.scene, self.layer, replace=self.how != "ADD", steel=True)
        except W.WorkshopError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        self.report({"INFO"}, text)
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_ws_doors_from_layer(bpy.types.Operator):
    """Puts doors in the walls from a layer of the DXF plan where doors are drawn on their own: a line along a wall
    gives a door as long as the line, a line across a wall (an open leaf) one as wide as the line is long. Each is of
    the Kind picked above when its width suits that kind, else of the kind its width gives (the line under it says
    which)"""

    bl_idname = "fresing.ws_doors_from_layer"
    bl_label = "Doors from layer"
    bl_options = {"REGISTER", "UNDO"}

    layer: EnumProperty(name="Layer", items=_layers, options={"SKIP_SAVE"},
                        description="The DXF plan's layer the doors are drawn on")

    @classmethod
    def poll(cls, context):
        return _dxf_layers(context) and maker_workshop.has_workshop(context.scene)

    def invoke(self, context, event):
        if not self.properties.is_property_set("layer"):
            self.layer = _likely(_layers(self, context), "DOOR")
        return self.execute(context)

    def execute(self, context):
        if not self.layer:
            self.report({"INFO"}, "Load a DXF plan first")
            return {"CANCELLED"}
        try:
            text = maker_workshop.doors_from_layer(context.scene, self.layer)
        except W.WorkshopError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        self.report({"INFO"}, text)
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_ws_rebuild(bpy.types.Operator):
    """Makes every part of the workshop again from its settings – after you changed or removed some of its objects
    by hand: a part moved or deleted by hand is put back. A material you put on a part yourself stays, and a copy you
    made of a part (Shift+D) becomes your own object outside the workshop"""

    bl_idname = "fresing.ws_rebuild"
    bl_label = "Rebuild all"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and maker_workshop.has_workshop(context.scene)

    def execute(self, context):
        try:
            built = maker_workshop.build(context.scene)
        except W.WorkshopError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        self.report({"INFO"}, f"The workshop was made again: {len(built)} parts")
        return {"FINISHED"}


class FRESING_OT_ws_remove(bpy.types.Operator):
    """Removes the workshop: its walls, roofs, doors, columns and lamps, and its settings. The floor plan stays.
    Ctrl+Z brings it back"""

    bl_idname = "fresing.ws_remove"
    bl_label = "Remove the workshop"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and maker_workshop.has_workshop(context.scene)

    def execute(self, context):
        maker_workshop.remove(context.scene)
        maker_window.redraw()
        self.report({"INFO"}, "The workshop was removed")
        return {"FINISHED"}


class FRESING_OT_ws_remove_item(bpy.types.Operator):
    """Removes the picked wall (with its doors and windows), corner (with its walls), door or window, or column.
    Ctrl+Z brings it back"""

    bl_idname = "fresing.ws_remove_item"
    bl_label = "Remove"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if context.scene is None:
            return False
        kind, _i, item = maker_workshop.picked(context.scene)
        return item is not None and kind != "room"

    def execute(self, context):
        try:
            text = maker_workshop.remove_picked(context.scene)
        except W.WorkshopError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        if not text:
            return {"CANCELLED"}
        self.report({"INFO"}, text)
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_ws_crane_lead(bpy.types.Operator):
    """Makes the lead motion "Lift and move" for the picked crane: its hook goes up from just inside the room's
    largest door, travels across at its highest and comes down over the machine's middle, half a metre above its top –
    or it says how far it gets. It follows the hall by itself; one you changed is kept and a new one made. Play it with
    Play and the slider under the button, or Lead motions in the top bar; Ctrl+Z takes it back"""

    bl_idname = "fresing.ws_crane_lead"
    bl_label = "Lift and move"
    bl_options = {"REGISTER", "UNDO"}

    crane: bpy.props.StringProperty(
        options={"SKIP_SAVE"}, description="The crane's id in the workshop (\"k1\"); empty = the picked one")

    @classmethod
    def poll(cls, context):
        if context.scene is None or not maker_workshop.has_workshop(context.scene):
            return False
        from . import maker_cranes
        return any(q.made for q in maker_cranes.placed(context.scene))

    def execute(self, context):
        from . import maker_cranes
        try:
            lm, words = maker_cranes.lift_and_move(context.scene, self.crane)
        except (W.WorkshopError, ValueError) as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        maker_window.redraw()
        crash = maker_cranes.crash_line(context.scene, self.crane or maker_cranes.picked(context.scene)[0])
        self.report({"WARNING" if crash else "INFO"},
                    f"Made the lead motion \"{lm.name}\": the hook {words.rstrip('.')}. " + (crash or "Press Play below"))
        return {"FINISHED"}


class FRESING_OT_ws_lamps_set(bpy.types.Operator):
    """Hangs this room's lamps high enough to clear its crane: writes the lamp drop the notice asks for into
    the room's Lamp drop (3 Rooms). Ctrl+Z takes it back"""

    bl_idname = "fresing.ws_lamps_set"
    bl_label = "Set it"
    bl_options = {"REGISTER", "UNDO"}

    room: bpy.props.StringProperty(options={"SKIP_SAVE"}, description="The room's id in the workshop")

    def execute(self, context):
        drops = [p.values["drop"][0] for p in maker_workshop.checked(context.scene)
                 if p.code == "crane_lamps" and p.where[1] == self.room]
        if not drops:
            self.report({"INFO"}, "The lamps of this room clear the crane already")
            return {"CANCELLED"}
        try:
            maker_workshop.set_room(context.scene, self.room, lamp_drop=min(drops))
        except (W.WorkshopError, ValueError) as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        maker_window.redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_ws_draw, FRESING_OT_ws_pick, FRESING_OT_ws_corner, FRESING_OT_ws_opening,
           FRESING_OT_ws_column, FRESING_OT_ws_from_layer, FRESING_OT_ws_doors_from_layer, FRESING_OT_ws_rebuild,
           FRESING_OT_ws_remove, FRESING_OT_ws_remove_item, FRESING_OT_ws_crane_lead,
           FRESING_OT_ws_lamps_set)
