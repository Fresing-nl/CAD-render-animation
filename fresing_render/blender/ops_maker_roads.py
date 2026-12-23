"""The Outdoor tab's **Roads** step (task 0629c; brief ``tasks/0629-roads.md``): draw a road with a few clicks, change
its points, join a side road, pin a height. The numbers are ``core/roads.py``'s (``tasks/0629/ROADS-API.md``), the
ribbons and holes 0629b's (``maker_roads``); this file turns clicks into those calls. The page is ``ui_maker_roads.py``;
taking hold of a road's points in the view with no button first is ``maker_roads_view.py``.

**Drawing** (``fresing.road_draw``, the kind picked first – owner 14 Dec): a click per point; from the second click on
the road really stands on the ground, its banks cut and filled at every click. A first or last click on another road joins
it there (a last one ends the road). Enter ends the road and the tool stays for the next one; Backspace takes the last
point back; Esc drops the road, a second Esc stops. Picking another kind while drawing changes the road being drawn.

**Undo** (CLAUDE.md 8, task 0565): the tool changes the project on its own clicks and lets Ctrl+Z through, so a finished
road pushes ONE step and the tool has no ``UNDO`` flag; while a road is half drawn Ctrl+Z is swallowed (Backspace takes a
point back). A dropped road pushes a step too: its objects came and went after the last one.

**One plain function per change** (``draw``, ``extend``, ``shift``, ``delete_point``, ``toggle_pin``, ``set_kind``,
``set_kerb`` …): the tool, the view, the page, tests and the PC check run the very same code. Each is one change of the
ground; none pushes an undo step. A refusal is a ``TerrainError`` with a plain sentence and leaves everything as it was.
"""

from __future__ import annotations

import math

import bpy
import numpy as np
from bpy.props import EnumProperty, StringProperty

from ..core import roads as R
from ..core import terrain as T
from . import maker_roads as MR
from . import maker_window
from . import ops_maker_water as OW

LET_GO = 3.0                     # m: a joined end pulled this far off the other road's corridor lets go of it
NEAR = 0.5                       # m: a click this near the last point is the same point
KERB_H, WALK = 0.12, 1.8         # m: what "Kerbs and pavements" puts on (the street kind's)
SHOULDER = 0.5                   # m: … and the shoulder a road without them needs at least
LIFT = 0.15                      # m the light form stands over the ground
WORDS = ("Click along the road · a click on another road joins it there · Enter ends it · Backspace: back · Esc stops")
MARKINGS = (("none", "None", "No lines on the road"),
            ("centre", "Centre line", "A dashed white line along the middle"),
            ("edges", "Edge lines", "A white line along both edges"),
            ("edges_centre", "Edges and centre", "Edge lines and a dashed centre line"))
TIPS = {"yard": "6 m wide, no lines and no kerb: a road on a site or a yard",
        "lane": "3.5 m wide, one lane for both ways, no lines",
        "road": "7 m wide with edge lines, a dashed centre line and gravel shoulders",
        "street": "6.5 m wide with kerbs, pavements and a dashed centre line",
        "track": "5 m wide, gravel painted into the ground",
        "farm": "3 m wide, two gravel wheel tracks with grass between them"}
ICONS = {"yard": "MESH_PLANE", "lane": "IPO_LINEAR", "road": "IPO_EASE_IN_OUT", "street": "SNAP_EDGE",
         "track": "FORCE_CURVE", "farm": "GP_MULTIFRAME_EDITING"}
KIND_ITEMS = [(k, R.KINDS[k].words, TIPS[k], ICONS[k], n) for n, k in enumerate(R.KIND_ORDER)]

SAID = {"text": "", "bad": False, "t": 0}        # the page's message row, and the terrain it was said about
LIGHT = {"road": None, "dots": [], "bad": False}  # the light form drawn by maker_roads_view (a Road not on the terrain)
_PROBLEMS: dict = {}

terrain = OW.terrain
_show = OW._show


# --------------------------------------------------------------------------------------------------------------------
# what is there, what is picked, what was said

def say(text: str, bad: bool = False, scene=None) -> None:
    t = terrain(scene if scene is not None else bpy.context.scene) if text else None
    SAID.update(text=" ".join(str(text).split()), bad=bool(bad), t=id(t) if t is not None else 0)


def said(scene) -> tuple[str, bool]:
    """(the last change's words, red) while the terrain is the one they were said about."""
    t = terrain(scene) if SAID["text"] else None
    if t is None or id(t) != SAID["t"]:
        return "", False
    return SAID["text"], SAID["bad"]


def road(scene, rid: str):
    t = terrain(scene)
    r = t.stamp(rid) if t is not None and rid else None
    return r if isinstance(r, R.Road) else None


def picked(scene):
    """The picked road, or None (nothing picked, or it went: undo, Remove)."""
    return road(scene, scene.fresing.maker.road_pick)


def pick(scene, rid: str, point: int | None = None) -> None:
    """Pick a road, and its point (0 = the first; None: keep it on the same road, else the first)."""
    mk = scene.fresing.maker
    if mk.road_pick != rid:
        mk.road_pick = rid
        point = 0 if point is None else point
    if point is not None and mk.road_point != point + 1:
        mk.road_point = point + 1


def point_of(scene, r) -> int:
    """The picked road's point the page shows (0 = the first)."""
    return min(max(scene.fresing.maker.road_point - 1, 0), len(r.points) - 1)


def end_of(r, i: int):
    """0 for a road's start, 1 for its end, None for a point between them."""
    return 0 if i == 0 else (1 if i == len(r.points) - 1 else None)


def height_at(r, i: int) -> float:
    """The road's own height at its point ``i``."""
    return float(r.z_centre(np.array([float(r.line().knot_s[i])]))[0])


def label(r) -> str:
    """One row of the list: "Lane 1 · 64 m", and what its ends are joined to."""
    joined = [j for j in r.joins if j]
    return f"{r.id} · {_show(r.line().length)}" + (f" · joins {' and '.join(joined)}" if joined else "")


def problems(scene, r) -> list:
    """The road's warnings in plain words (``core/roads.problems``), worked out once per change of the ground."""
    t = terrain(scene)
    if t is None or r is None:
        return []
    key = (id(t), t.version, r.id)
    if _PROBLEMS.get("key") != key:
        _PROBLEMS.clear()
        _PROBLEMS.update(key=key, words=R.problems(t, r))
    return _PROBLEMS["words"]


def road_at(t, x: float, y: float, skip=()):
    """The road whose surface (carriageway and pavements) lies under (x, y), or None."""
    best = None
    for r in R.roads(t):
        if r.id in skip:
            continue
        _s, o, a, near = r.locate(np.array([float(x)]), np.array([float(y)]), far=r.edge + 1.0)
        if near[0] and a[0] <= 0.0 and abs(o[0]) <= r.edge and (best is None or abs(o[0]) < best[0]):
            best = (abs(float(o[0])), r)
    return best[1] if best else None


# --------------------------------------------------------------------------------------------------------------------
# the changes – one plain function each

def _need(scene):
    t = terrain(scene)
    if t is None:
        raise T.TerrainError("Make the terrain first (Outdoor > 1 Ground area)")
    return t


def _xy(p) -> tuple:
    return float(p[0]), float(p[1])


def draw(scene, kind: str, points, start: str = "", end: str = "") -> str:
    """A road of ``kind`` through ``points``; ``start`` / ``end`` = the roads its ends join. Picked; returns its id."""
    _need(scene)
    r = MR.add(scene, kind, [_xy(p) for p in points], joins=(start, end))
    pick(scene, r.id, 0)
    return r.id


def extend(scene, rid: str, xy, main: str = "") -> None:
    """One more point after a road's last; on the road ``main`` it joins that road there."""
    r = road(scene, rid)
    MR._change(scene, lambda t: R.move(t, rid, refit=True, points=(*r.points, _xy(xy)), joins=(r.joins[0], main)),
               {rid} | ({main} if main else set()))


def snapshot(scene) -> dict:
    """Every road's settings: what ``shift`` starts from and ``put_back`` brings back."""
    return {r.id: R._settings(r) for r in MR.roads(scene)}


def _restore(t, snap: dict) -> None:
    for r in reversed(R.roads(t)):
        back = {k: v for k, v in snap.get(r.id, {}).items() if k != "id" and getattr(r, k) != v}
        if back:
            t.move_stamp(r.id, **back)


def put_back(scene, snap: dict) -> None:
    """Every road as it was in ``snap`` (a drag given up)."""
    MR._change(scene, lambda t: _restore(t, snap), set(snap))


def moved(t, was: dict, i: int, xy, new: bool = False) -> dict:
    """The settings of a road (``was``: its settings) with point ``i`` at ``xy`` – ``new``: a point put in before
    ``i``. An end dropped on another road joins it; a joined end slides along its road, and lets go of it when it is
    pulled more than ``LET_GO`` off it."""
    xy = _xy(xy)
    pts, pins = list(was["points"]), dict(was["pins"])
    joins, ends = list(was["joins"]), list(was["ends"])
    if new:
        pts.insert(i, xy)
        pins = {(j + 1 if j >= i else j): z for j, z in pins.items()}
    else:
        pts[i] = xy
        k = 0 if i == 0 else (1 if i == len(pts) - 1 else None)
        if k is not None:
            main = road_at(t, *xy, skip={was["id"]})
            old = t.stamp(joins[k]) if joins[k] else None
            if main is None and isinstance(old, R.Road):
                far = old.outer + LET_GO
                _s, o, a, near = old.locate(np.array([xy[0]]), np.array([xy[1]]), far=far + 1.0)
                if near[0] and a[0] <= 0.0 and abs(o[0]) <= far:
                    main = old
            if main is not None:
                joins[k] = main.id
            elif joins[k]:
                joins[k], ends[k] = "", ()
                pins.pop(i, None)
    return {**was, "points": tuple(pts), "pins": tuple(sorted(pins.items())), "joins": tuple(joins),
            "ends": tuple(ends)}


def shift(scene, rid: str, i: int, xy, new: bool = False, snap: dict | None = None) -> None:
    """Point ``i`` of a road to ``xy`` (``new``: a point put in there) – ``moved``'s rules. ``snap``: the roads at a
    drag's start; the change is worked out from them, so a drag's way does not matter, only where it ends. Refused:
    every road is as in ``snap`` and the reason is raised."""
    _need(scene)
    snap = snap if snap is not None else snapshot(scene)
    was = snap[rid]
    out = []

    def fn(t):
        for sid, old in snap.items():               # the side roads as they were (they follow anew)
            r = t.stamp(sid)
            if sid != rid and r is not None:
                back = {k: v for k, v in old.items() if k != "id" and getattr(r, k) != v}
                if back:
                    t.move_stamp(sid, **back)
        s = moved(t, was, i, xy, new)
        s.pop("id")
        try:
            R.move(t, rid, refit=True if s["joins"] != was["joins"] else None, **s)
        except T.TerrainError as exc:
            _restore(t, snap)
            out.append(exc)
    MR._change(scene, fn, {rid} | set(was["joins"]) - {""} | {k for k, v in snap.items() if rid in v["joins"]})
    if out:
        raise out[0]


def delete_point(scene, rid: str, i: int) -> None:
    MR.delete_point(scene, rid, i)


def toggle_pin(scene, rid: str, i: int) -> bool:
    """Pin the road's height at point ``i`` where it is now, or let it go again; returns whether it is pinned now."""
    r = road(scene, rid)
    if i in dict(r.pins) and not (end_of(r, i) is not None and r.joins[end_of(r, i)]):
        MR.unpin(scene, rid, i)
        return False
    MR.pin(scene, rid, i, round(height_at(r, i), 3))
    return True


def set_kind(scene, rid: str, kind: str) -> None:
    """Another kind: its width, lines, kerbs, surface and slopes; the points, heights and joins stay."""
    MR.change(scene, rid, **R.kind_settings(kind))


def set_kerb(scene, rid: str, on: bool) -> None:
    r = road(scene, rid)
    if on:
        MR.change(scene, rid, kerb_h=KERB_H, walk=WALK)
    else:
        MR.change(scene, rid, kerb_h=0.0, walk=0.0, shoulder=max(r.shoulder, SHOULDER))


def set_follow(scene, rid: str, on: bool) -> None:
    MR.change(scene, rid, refit=bool(on) or None, follow=bool(on))


def remove(scene, rid: str) -> None:
    MR.remove(scene, rid)
    if scene.fresing.maker.road_pick == rid:
        scene.fresing.maker.road_pick = ""


# --------------------------------------------------------------------------------------------------------------------
# the page's fields (props.FRMaker road_*): read from and written to the terrain's store, nothing kept twice

def field_get(scene, setting: str, default):
    r = picked(scene)
    if r is None:
        return default
    if setting == "kind":
        return R.KIND_ORDER.index(r.kind)
    if setting == "markings":
        return R.MARKINGS.index(r.markings)
    if setting == "kerb":
        return r.kerb_h > 0
    if setting == "height":
        return height_at(r, point_of(scene, r))
    return type(default)(getattr(r, setting))


def field_set(scene, setting: str, value) -> None:
    """A field changed on the page: the change, or its refusal on the message row. Blender pushes the undo step."""
    r = picked(scene)
    if r is None or field_get(scene, setting, value) == value:
        return
    try:
        if setting == "kind":
            set_kind(scene, r.id, R.KIND_ORDER[int(value)])
        elif setting == "markings":
            MR.change(scene, r.id, markings=R.MARKINGS[int(value)])
        elif setting == "kerb":
            set_kerb(scene, r.id, bool(value))
        elif setting == "follow":
            set_follow(scene, r.id, bool(value))
        elif setting == "height":
            MR.pin(scene, r.id, point_of(scene, r), round(float(value), 3))
        else:
            MR.change(scene, r.id, **{setting: round(float(value), 4)})
        say("")
    except T.TerrainError as exc:
        say(str(exc), bad=True)
    maker_window.redraw()


# --------------------------------------------------------------------------------------------------------------------
# the page's buttons

def _refuse(op, exc) -> set:
    text = " ".join(str(exc).split()) or type(exc).__name__
    say(text, bad=True)
    op.report({"ERROR"}, text)
    maker_window.redraw()
    return {"CANCELLED"}


class _OnPicked:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and picked(context.scene) is not None

    def execute(self, context):
        try:
            say(self.work(context.scene, picked(context.scene)))
        except T.TerrainError as exc:
            return _refuse(self, exc)
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_road_pick(bpy.types.Operator):
    """Picks this road: its settings show under the list and its points show in the view. A click on the road in the
    view does the same"""

    bl_idname = "fresing.road_pick"
    bl_label = "Pick a road"
    bl_options = {"REGISTER", "UNDO"}

    rid: StringProperty(name="Road", default="", options={"SKIP_SAVE", "HIDDEN"}, description="The road to pick")

    def execute(self, context):
        pick(context.scene, self.rid)
        say("")
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_road_remove(_OnPicked, bpy.types.Operator):
    """Takes the picked road away: the ground comes back as it was under it. Side roads that joined it stay and end
    where they are. Ctrl+Z brings it back"""

    bl_idname = "fresing.road_remove"
    bl_label = "Remove the road"

    def work(self, scene, r) -> str:
        rid = r.id
        remove(scene, rid)
        return f"{rid} was removed"


class FRESING_OT_road_pin(_OnPicked, bpy.types.Operator):
    """Pins the road's height at this point where it is now, or lets it go again. A pinned point keeps its height when
    you change the ground; Follow the ground goes off. A right click on a point in the view does the same"""

    bl_idname = "fresing.road_pin"
    bl_label = "Pin the height"

    def work(self, scene, r) -> str:
        return pin_words(scene, r.id, point_of(scene, r))


class FRESING_OT_road_point_remove(_OnPicked, bpy.types.Operator):
    """Deletes this point: the road runs straight on from the point before it to the one after. X with the mouse over
    a point in the view does the same"""

    bl_idname = "fresing.road_point_remove"
    bl_label = "Delete the point"

    def work(self, scene, r) -> str:
        i = point_of(scene, r)
        delete_point(scene, r.id, i)
        return f"Point {i + 1} of {r.id} was deleted"


def pin_words(scene, rid: str, i: int) -> str:
    """``toggle_pin`` and what it did, in words."""
    had = road(scene, rid).follow
    if toggle_pin(scene, rid, i):
        return (f"Point {i + 1} is pinned at {_show(height_at(road(scene, rid), i))}"
                + (" – Follow the ground is off" if had else ""))
    return f"Point {i + 1} is free again"


class FRESING_MT_road_add(bpy.types.Menu):
    """The kinds of road: pick one, then click the road in the window's view"""

    bl_idname = "FRESING_MT_road_add"
    bl_label = "Add road"

    def draw(self, _context):
        for k, words, _tip, icon, _n in KIND_ITEMS:
            self.layout.operator("fresing.road_draw", text=words, icon=icon).kind = k


# --------------------------------------------------------------------------------------------------------------------
# drawing a road

def drawing():
    """The running Draw a road tool, or None."""
    op = OW._TOOL.get("op") if OW.running() else None
    return op if getattr(op, "bl_idname", "") in (FRESING_OT_road_draw.bl_idname, "FRESING_OT_road_draw") else None


def light(kind: str, points, bad: bool = False, base: dict | None = None) -> None:
    """The light form that follows the mouse: a road (not on the terrain) through ``points``."""
    LIGHT.update(road=None, bad=bad)
    if len(points) > 1:
        try:
            r = R.Road(**{**(base or {"id": "(light)", **R.kind_settings(kind)}), "points": tuple(map(_xy, points)),
                          "joins": ("", ""), "ends": ((), ()), "pins": ()})
            r.line()
            LIGHT["road"] = r
        except (ValueError, T.TerrainError):
            pass


def no_light() -> None:
    LIGHT.update(road=None, dots=[], bad=False)


class FRESING_OT_road_draw(OW._WaterTool, bpy.types.Operator):
    """Draws a road in the window's view: click along it, Enter ends it. The ground is cut and filled for it at every
    click. Start or end on another road to join it there"""

    bl_idname = "fresing.road_draw"
    bl_label = "Draw a road"
    bl_options = set()                   # no UNDO: every finished road pushes its own step (task 0565)

    kind: EnumProperty(name="Kind", items=KIND_ITEMS, default="yard", options={"SKIP_SAVE"},
                       description="The kind of road: its width, lines, kerbs and surface. You can change them after")

    @classmethod
    def description(cls, context, properties):
        k = getattr(properties, "kind", "yard")
        return f"{TIPS.get(k, '')}. Then click along the road in the window's view; Enter ends it, Esc stops"

    def invoke(self, context, event):
        on = drawing()
        if on is not None and on is not self:            # another kind while drawing: the road being drawn gets it
            on.other_kind(context.scene, self.kind)
            return {"CANCELLED"}
        self._kind, self._pts, self._from, self._rid, self._made = self.kind, [], "", "", 0
        OW._TOOL["kind"] = "ROAD"
        say("")
        no_light()
        return self.begin(context, WORDS)

    # ---- the road being drawn

    def other_kind(self, scene, kind: str) -> None:
        self._kind = kind
        if self._rid:
            try:
                set_kind(scene, self._rid, kind)
            except T.TerrainError as exc:
                self._bad(exc)
                return
        maker_window.say(f"{R.KINDS[kind].words} · {WORDS}")
        maker_window.redraw()

    def _bad(self, exc) -> None:
        text = " ".join(str(exc).split())
        say(text, bad=True)
        maker_window.say(text + (" · Backspace: back" if self._pts else "") + " · Esc stops", bad=True)
        maker_window.redraw()

    def _here(self, scene) -> bool:
        if self._rid and road(scene, self._rid) is None:
            self._rid, self._pts = "", []
        return bool(self._rid)

    def click(self, scene, p) -> None:
        """One click on the ground."""
        t = terrain(scene)
        if self._pts and math.dist(self._pts[-1], p) < NEAR:
            return
        main = road_at(t, *p, skip={self._rid})
        main = main.id if main is not None else ""
        if not self._pts:
            self._pts, self._from = [p], main
            maker_window.say((f"Starts on {main} · " if main else "") + WORDS)
            return
        try:
            if self._rid:
                extend(scene, self._rid, p, main)
            else:
                self._rid = draw(scene, self._kind, (self._pts[0], p), self._from, main)
        except T.TerrainError as exc:
            self._bad(exc)
            return
        self._pts.append(p)
        say("")
        if main:
            self.done(scene)                             # it ends where it joins
            return
        maker_window.say(f"{len(self._pts)} points, {_show(road(scene, self._rid).line().length)} · {WORDS}")

    def done(self, scene) -> None:
        """The road is finished: picked, one undo step, the tool ready for the next one."""
        rid, self._rid, self._pts, self._from = self._rid, "", [], ""
        no_light()
        if road(scene, rid) is None:
            return
        self._made += 1
        pick(scene, rid, 0)
        OW._push("Draw a road")
        words = problems(scene, road(scene, rid))
        say(f"Made: {label(road(scene, rid))}" + (f" – {words[0]}" if words else ""), bad=bool(words))
        maker_window.say(f"{rid} was made · click to draw another · Esc stops")
        maker_window.redraw()

    def back(self, scene) -> None:
        """Backspace: the last point goes; with two left the road goes and its first point stays."""
        if self._rid:
            if len(self._pts) > 2:
                delete_point(scene, self._rid, len(road(scene, self._rid).points) - 1)
            else:
                remove(scene, self._rid)
                self._rid = ""
        if self._pts:
            self._pts.pop()
        maker_window.say(WORDS)

    def drop(self, scene) -> None:
        """Esc: the road being drawn goes. Its objects came and went after the last undo step: one step (task 0565)."""
        if self._rid:
            remove(scene, self._rid)
            OW._push("Road dropped")
        self._rid, self._pts, self._from = "", [], ""
        maker_window.say("The road was dropped · " + WORDS)

    def _show_light(self, scene, mouse=None) -> None:
        t = terrain(scene)
        pts = list(self._pts) + ([mouse] if mouse is not None else [])
        light(self._kind, pts if mouse is not None else [])
        LIGHT["dots"] = OW._lifted(t, self._pts) if t is not None else []
        maker_window.redraw()

    def finish(self, how: str = "CANCELLED") -> set:
        no_light()
        return super().finish(how)

    def _stop(self, scene) -> set:
        if self._here(scene):                            # another tool, the window closed: a road that stands is kept
            self.done(scene)
        return self.finish("FINISHED" if self._made else "CANCELLED")

    def modal(self, context, event):
        scene = context.scene
        if self.gone() or self._end_asked or terrain(scene) is None:
            return self._stop(scene)
        if event.type in OW.NAVIGATE or event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        self._here(scene)
        if OW._undo_key(event):
            if self._pts:
                maker_window.say("Backspace takes the last point back; Esc drops this road · " + WORDS)
                return {"RUNNING_MODAL"}
            say("")
            return {"PASS_THROUGH"}
        press = event.value == "PRESS"
        if event.type in {"ESC", "RIGHTMOUSE"} and press:
            if not self._pts:
                return self.finish("FINISHED" if self._made else "CANCELLED")
            self.drop(scene)
            self._show_light(scene)
            return {"RUNNING_MODAL"}
        if event.type == "BACK_SPACE" and press:
            try:
                self.back(scene)
            except T.TerrainError as exc:
                self._bad(exc)
            self._show_light(scene)
            return {"RUNNING_MODAL"}
        if event.type in {"RET", "NUMPAD_ENTER"} and press:
            if self._rid:
                self.done(scene)
            else:
                maker_window.say("A road needs 2 points · " + WORDS, bad=bool(self._pts))
            return {"RUNNING_MODAL"}
        if event.type not in OW.MOVES and event.type != "LEFTMOUSE":
            return {"RUNNING_MODAL"}
        g = self.ground(event)
        if g is None:                                    # the page, another area: the user's own clicks
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" else {"RUNNING_MODAL"}
        p = (g[0], g[1])
        if event.type == "LEFTMOUSE" and press:
            self.click(scene, p)
        self._show_light(scene, p if self._pts else None)
        return {"RUNNING_MODAL"}


# --------------------------------------------------------------------------------------------------------------------
# the Map view

MAP_COLOURS = {"yard": (0.75, 0.75, 0.78), "lane": (0.95, 0.85, 0.45), "road": (1.0, 0.62, 0.2),
               "street": (0.96, 0.96, 0.96), "track": (0.80, 0.62, 0.42), "farm": (0.68, 0.80, 0.42)}
_MAP: dict = {}


def edge_lines(r, step: float = 1.0) -> tuple:
    """(left edge, right edge) of a road's surface: (n, 2) points about ``step`` m apart along it."""
    L = r.line().length
    s = np.linspace(0.0, L, max(2, int(L / step) + 1))
    return r.place(s, np.full(s.shape, r.edge)), r.place(s, np.full(s.shape, -r.edge))


def map_shapes(scene) -> list:
    """[(kind's colour, left edge, right edge)] of every road, worked out once per change of the ground."""
    t = terrain(scene)
    if t is None:
        return []
    key = (id(t), t.version)
    if _MAP.get("key") != key:
        _MAP.clear()
        _MAP.update(key=key, shapes=[(MAP_COLOURS[r.kind], *edge_lines(r)) for r in R.roads(t)])
    return _MAP["shapes"]


def draw_map(scene) -> None:
    """The roads over the Map's picture (called by ``maker_map.draw_view``): filled in their kind's colour, both edges
    drawn dark."""
    shapes = map_shapes(scene)
    if not shapes:
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    gpu.state.depth_test_set("NONE")
    gpu.state.blend_set("ALPHA")
    flat = gpu.shader.from_builtin("UNIFORM_COLOR")
    line = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    vp = gpu.state.viewport_get()
    line.uniform_float("viewportSize", (vp[2], vp[3]))
    for col, a, b in shapes:
        strip = [(float(x), float(y), 0.0) for pq in zip(a, b) for x, y in pq]
        flat.uniform_float("color", (*col, 0.85))
        batch_for_shader(flat, "TRI_STRIP", {"pos": strip}).draw(flat)
        line.uniform_float("lineWidth", 1.5)
        line.uniform_float("color", (0.05, 0.05, 0.05, 1.0))
        for e in (a, b):
            batch_for_shader(line, "LINE_STRIP", {"pos": [(float(x), float(y), 0.0) for x, y in e]}).draw(line)
    gpu.state.blend_set("NONE")


CLASSES = (FRESING_OT_road_pick, FRESING_OT_road_remove, FRESING_OT_road_pin, FRESING_OT_road_point_remove,
           FRESING_OT_road_draw, FRESING_MT_road_add)
