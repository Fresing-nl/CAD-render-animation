"""The Workshop tab's view tools for mezzanines, stairs and floor markings (task 0624c; DESIGN §6 of prep P0624).

Click tools in the Surroundings maker's view, made like 0620b's (``ops_maker_workshop._WsTool``: the view's navigation
passes through, ``floor_at`` gives the floor point and the metres a pixel spans, what to do next stands on the help
line). What they work out is ``core/workshop_mezz_view.py``'s; what they change goes through 0624a's calls in
``maker_workshop`` – so a tool makes exactly the dict those calls make.

| Tool | Id | Clicks |
| --- | --- | --- |
| Draw mezzanine | ``fresing.ws_mezzanine`` | two corners of the deck (they catch on the rooms' wall faces and corners, columns, other decks and the plan's lines); along the room's ridge unless the first corner caught on a wall or line at another angle; it gets a stair where one fits. **Press on a deck and drag** to move it (a corner catches on a wall face, a corner or a column); Ctrl = no catching; Esc drops the first corner / puts a dragged deck back (a second Esc stops) |
| Add stair | ``fresing.ws_stair`` | the mezzanine edge nearest the mouse shows the stair (red, with the reason on the help line, where it cannot stand); Tab turns its run (out / left / right); a click puts it there |
| Draw marking | ``fresing.ws_marking`` | the kind picked on the button (Walkway, Line, Zone, Hatched area); a chain of clicks; Enter or a double click (a click on the last point again) ends, a click on the first point closes it; Backspace = the last point back; Esc drops the chain (a second Esc stops) |

**Undo** (CLAUDE.md section 8, task 0565): each tool pushes one undo step after every finished change
(``ops_panels.undo_step``) and has no ``UNDO`` flag. While a first corner is down, a deck is dragged or a chain is half
drawn, Ctrl+Z is swallowed (Esc / Backspace instead): nothing has changed yet. A dragged deck changes the project once,
at the release (one step).

**The page's row** (0624b): ``draw_row(layout)`` draws the three buttons in one row (``ROW``); it belongs in 0624b's
step "Mezzanines", above the list – see the report of 0624c.
"""

from __future__ import annotations

import math

import bpy
from bpy.props import EnumProperty, FloatProperty

from ..core import workshop as W
from ..core import workshop_mezz as MZ
from ..core import workshop_mezz_view as V
from . import maker_window, maker_workshop
from . import maker_workshop_draw as DR
from .ops_maker_workshop import _push, _segments, _show, _undo_key, _WsTool

KIND_ITEMS = [("walkway", "Walkway", "A walkway: two lines along the path you click, the walkway's width apart"),
              ("line", "Line", "A painted line along the path you click"),
              ("zone", "Zone", "A painted outline round the area you click (it closes by itself)"),
              ("hatch", "Hatched area", "An area with yellow stripes inside the outline you click")]
RUNS_WORDS = {"out": "out from the deck", "left": "along the edge to the left", "right": "along the edge to the right"}


def _words(kind: str) -> str:
    return V.SNAP_WORDS.get(kind, "") or "none"


def _ws(scene):
    try:
        return maker_workshop.get(scene)
    except W.WorkshopError:
        return None


class _Snaps:
    """The tool's snapper, made again when the workshop's text (or the deck left out) changes."""

    def __init__(self):
        self.key = None
        self.snapper = None

    def get(self, scene, skip: str = "", ctrl: bool = False):
        if ctrl:
            return V.NoSnap
        key = (maker_workshop.state(scene).workshop, skip)
        if self.key != key:
            ws = _ws(scene)
            self.snapper = V.Snapper(ws, _segments(scene), skip=skip) if ws is not None else V.NoSnap
            self.key = key
        return self.snapper


def _problem(scene) -> str:
    line = maker_workshop.problem_line(scene)
    return f" · {line}" if line else ""


# ------------------------------------------------------------------------------------------------- Draw mezzanine

class FRESING_OT_ws_mezzanine(_WsTool, bpy.types.Operator):
    """Draws a mezzanine: click two corners of its deck in the view – they catch on the rooms' walls and corners,
    columns and other decks. It lies along the room's ridge (or along the wall the first corner caught on), as high
    as the roof leaves room for, with a stair where one fits. Press on a deck and drag it to move it. Hold Ctrl for no
    catching. Esc stops"""

    bl_idname = "fresing.ws_mezzanine"
    bl_label = "Draw mezzanine"
    bl_options = set()                       # no UNDO: every finished change pushes its own step (task 0565)
    WHO = "mezz"
    WORDS = ("Click the first corner of the deck · press on a deck and drag it to move it · Ctrl: no catching · "
             "Esc stops")
    SECOND = "Click the opposite corner · Ctrl: no catching · Esc drops the first corner"
    DRAG = "Release to put the mezzanine down · Ctrl: no catching · Esc puts it back"

    @classmethod
    def poll(cls, context):
        return context.scene is not None and maker_workshop.has_workshop(context.scene)

    def began(self):
        return self._drag[1] if self._drag is not None else self._a.point if self._a is not None else None

    def invoke(self, context, event):
        if _ws(context.scene) is None:
            self.report({"INFO"}, "Draw the walls first")
            return {"CANCELLED"}
        self._a = None                       # the first corner (a Snap)
        self._drag = None                    # (mezzanine id, grab point, (x, y) now)
        self._snaps = _Snaps()
        self._decks_key = None
        self._made = 0
        self._decks(context.scene)
        maker_window.say(self.WORDS)
        return self.start_tool(context)

    def _decks(self, scene, skip: str = "") -> None:
        key = (maker_workshop.state(scene).workshop, skip)
        if self._decks_key != key:
            ws = _ws(scene)
            DR.DRAW["decks"] = V.shapes(ws, skip=skip) if ws is not None else []
            self._decks_key = key

    def _drop(self, scene) -> None:
        self._a = None
        self._drag = None
        DR.DRAW.update(mezz=[], clicks=[])
        self._decks(scene)

    def _put(self, scene, b) -> None:
        """The second corner: the mezzanine is made (one undo step)."""
        a = self._a
        ws = _ws(scene)
        try:
            rid, settings = V.from_corners(ws, a.point, b.point, a.along)
            mid = maker_workshop.add_mezzanine(scene, rid, **settings)
        except W.WorkshopError as e:
            maker_window.say(str(e) + " · " + self.SECOND, a.point, b.point, bad=True)
            return
        self._made += 1
        _push("Draw mezzanine")
        maker_workshop.state(scene).pick = f"mezzanine {mid}"
        self._drop(scene)
        d = MZ.entry(_ws(scene), mid)
        stair = "with a stair" if d.get("stairs") else "no stair fits – add one with Add stair"
        maker_window.say(f"Mezzanine {mid}: {_show(d['length'])} x {_show(d['depth'])}, deck at {_show(d['deck'])}, "
                         f"{stair}{_problem(scene)} · " + self.WORDS)

    def _let_go(self, scene) -> None:
        """A dragged deck put down: its place changes once (one undo step)."""
        mid, _grab, at = self._drag
        d = MZ.entry(_ws(scene), mid)
        self._drag = None
        DR.DRAW["mezz"] = []
        if d is None or at is None or (abs(at[0] - d.get("x", 0.0)) < 1e-6 and abs(at[1] - d.get("y", 0.0)) < 1e-6):
            self._decks(scene)
            maker_window.say(self.WORDS)
            return
        try:
            maker_workshop.set_mezzanine(scene, mid, x=at[0], y=at[1])
        except W.WorkshopError as e:
            self._decks(scene)
            maker_window.say(str(e) + " · " + self.WORDS, bad=True)
            return
        self._made += 1
        _push("Move mezzanine")
        self._decks(scene)
        maker_window.say(f"Mezzanine {mid} moved{_problem(scene)} · " + self.WORDS)

    def modal(self, context, event):
        scene = context.scene
        ws = _ws(scene)
        if self.gone() or ws is None:
            return self.end(context)
        if self.passes(event):
            return {"PASS_THROUGH"}
        if _undo_key(event):
            if self._a is not None or self._drag is not None:
                maker_window.say("Nothing has changed yet: Esc drops it · " + self.WORDS)
                return {"RUNNING_MODAL"}
            return {"PASS_THROUGH"}                          # the decks are read again at the next event
        if self.stops(event):
            if self._a is not None or self._drag is not None:
                was = "The mezzanine is back" if self._drag is not None else "The corner was dropped"
                self._drop(scene)
                maker_window.say(f"{was} · " + self.WORDS)
                return {"RUNNING_MODAL"}
            return self.end(context, "FINISHED" if self._made else "CANCELLED")
        self._decks(scene, self._drag[0] if self._drag else "")
        if event.type not in {"MOUSEMOVE", "LEFTMOUSE", "LEFT_CTRL", "RIGHT_CTRL"}:
            return {"RUNNING_MODAL"}
        f = self.floor(context, event)
        if f is None:
            if self._drag is not None and event.type == "LEFTMOUSE" and event.value == "RELEASE":
                self._let_go(scene)
                return {"RUNNING_MODAL"}
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" and self._drag is None else {"RUNNING_MODAL"}
        p, r = f[:2], self.radius(f)
        if self._drag is not None:
            mid, grab, _at = self._drag
            snapper = self._snaps.get(scene, mid, event.ctrl)
            x, y, caught = V.dragged(ws, mid, grab, p, r, snapper)
            self._drag = (mid, grab, (x, y))
            DR.DRAW["mezz"] = V.shapes(ws, only=mid, at=(x, y))
            if event.type == "LEFTMOUSE" and event.value == "RELEASE":
                self._let_go(scene)
                return {"RUNNING_MODAL"}
            d = MZ.entry(ws, mid)
            maker_window.say(self.DRAG, (d["x"], d["y"]), (x, y), _words(caught.kind if caught else "none"),
                             _show(math.dist((d["x"], d["y"]), (x, y))))
            return {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            return {"RUNNING_MODAL"}                         # (keeps what the click said on the help line)
        if self._a is None and event.type == "LEFTMOUSE" and event.value == "PRESS":
            mid = V.deck_at(ws, p)
            if mid:
                self._drag = (mid, p, None)
                maker_workshop.state(scene).pick = f"mezzanine {mid}"
                self._decks(scene, mid)
                DR.DRAW["mezz"] = V.shapes(ws, only=mid)
                maker_window.say(self.DRAG)
                return {"RUNNING_MODAL"}
        s = self._snaps.get(scene, "", event.ctrl).snap(p, r)
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            if self._a is None:
                self._a = s
                DR.DRAW.update(clicks=[s.point], point=None)
                maker_window.say(self.SECOND, s.point, s.point, _words(s.kind))
                return {"RUNNING_MODAL"}
            self._put(scene, s)
            return {"RUNNING_MODAL"}
        if self._a is None:
            DR.DRAW["point"] = s.point
            maker_window.say(self.WORDS, None, s.point, _words(s.kind))
            return {"RUNNING_MODAL"}
        DR.DRAW["point"] = None
        pts, (length, depth) = V.outline(ws, self._a.point, s.point, self._a.along)
        DR.DRAW["mezz"] = [pts]
        maker_window.say(self.SECOND, self._a.point, s.point, _words(s.kind),
                         f"{_show(length)} x {_show(depth)}")
        return {"RUNNING_MODAL"}


# ------------------------------------------------------------------------------------------------------ Add stair

class FRESING_OT_ws_stair(_WsTool, bpy.types.Operator):
    """Adds a stair to a mezzanine: move the mouse to an edge of its deck – the stair shows there, red when it cannot
    stand there (the help line says why) – and click. Tab turns it: out from the deck, or along the edge to the left
    or right. Change its width on the page afterwards. Esc stops"""

    bl_idname = "fresing.ws_stair"
    bl_label = "Add stair"
    bl_options = set()
    WHO = "stair"

    width: FloatProperty(name="Width", default=1.0, min=MZ.STAIR_WIDTH[0], max=MZ.STAIR_WIDTH[1], unit="LENGTH",
                         options={"SKIP_SAVE"},
                         description="The stair's clear width – at least 0.8 m (EN ISO 14122-3)")

    @classmethod
    def poll(cls, context):
        if context.scene is None or not maker_workshop.has_workshop(context.scene):
            return False
        ws = _ws(context.scene)
        return ws is not None and bool(MZ._read(ws))

    def words(self) -> str:
        return (f"Point at an edge of a mezzanine and click to put a stair there · Tab: it runs "
                f"{RUNS_WORDS[MZ.RUNS[self._run]]} · Esc stops")

    def invoke(self, context, event):
        ws = _ws(context.scene)
        if ws is None or not MZ._read(ws):
            self.report({"INFO"}, "Draw a mezzanine first")
            return {"CANCELLED"}
        self._run = 0
        self._p = None
        self._made = 0
        self._decks_key = None
        maker_window.say(self.words())
        return self.start_tool(context)

    def _show_decks(self, scene) -> None:
        key = maker_workshop.state(scene).workshop
        if self._decks_key != key:
            ws = _ws(scene)
            DR.DRAW["decks"] = V.shapes(ws) if ws is not None else []
            self._decks_key = key

    def _place(self, scene, p, r):
        ws = _ws(scene)
        if ws is None:
            return None
        return V.stair_at(ws, p, r, self.width, MZ.RUNS[self._run], show=_show)

    def _hover(self, scene, p, r):
        pl = self._place(scene, p, r)
        DR.DRAW["stair"] = (pl.loops, bool(pl.why)) if pl is not None else None
        if pl is None:
            maker_window.say(self.words(), None, p, "none")
        else:
            label = f"{pl.stair['edge']} edge, {_show(pl.stair['at'])} from its middle"
            maker_window.say((pl.why + " · " if pl.why else "") + self.words(), None, p, "none", label,
                             bad=bool(pl.why))
        return pl

    def modal(self, context, event):
        scene = context.scene
        ws = _ws(scene)
        if self.gone() or ws is None or not MZ._read(ws):
            return self.end(context, "FINISHED" if self._made else "CANCELLED")
        if self.passes(event):
            return {"PASS_THROUGH"}
        if _undo_key(event):
            return {"PASS_THROUGH"}                          # nothing is pending
        if self.stops(event):
            return self.end(context, "FINISHED" if self._made else "CANCELLED")
        self._show_decks(scene)
        if event.type == "TAB" and event.value == "PRESS":
            self._run = (self._run + 1) % len(MZ.RUNS)
            if self._p is not None:
                self._hover(scene, *self._p)
            else:
                maker_window.say(self.words())
            return {"RUNNING_MODAL"}
        if event.type not in {"MOUSEMOVE", "LEFTMOUSE"}:
            return {"RUNNING_MODAL"}
        f = self.floor(context, event)
        if f is None:
            DR.DRAW["stair"] = None
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" else {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            return {"RUNNING_MODAL"}
        self._p = (f[:2], self.radius(f))
        pl = self._hover(scene, *self._p)
        if event.type == "LEFTMOUSE" and event.value == "PRESS" and pl is not None:
            if pl.why:
                return {"RUNNING_MODAL"}
            try:
                k = maker_workshop.add_stair(scene, pl.mid, **pl.stair)
            except W.WorkshopError as e:
                maker_window.say(str(e) + " · " + self.words(), bad=True)
                return {"RUNNING_MODAL"}
            self._made += 1
            _push("Add stair")
            maker_workshop.state(scene).pick = f"mezzanine {pl.mid}"
            DR.DRAW["stair"] = None
            maker_window.say(f"Stair {k + 1} of mezzanine {pl.mid} added{_problem(scene)} · " + self.words())
        return {"RUNNING_MODAL"}


# ------------------------------------------------------------------------------------------------- Draw marking

class FRESING_OT_ws_marking(_WsTool, bpy.types.Operator):
    """Draws a floor marking – a walkway, a line, a zone or a hatched area: click its points on the floor one after
    the other. Enter or a double click ends it, a click on the first point closes it; Backspace takes the last point
    back. Points catch on the walls' faces, corners, columns and the plan's lines; hold Ctrl for no catching. Esc
    stops"""

    bl_idname = "fresing.ws_marking"
    bl_label = "Draw marking"
    bl_options = set()
    WHO = "marking"

    kind: EnumProperty(name="Kind", items=KIND_ITEMS, default="walkway",
                       description="What the clicked path becomes: a walkway, a line, a zone or a hatched area")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and maker_workshop.has_workshop(context.scene)

    def began(self):
        return self._chain.points[0] if self._chain.points else None

    def words(self) -> str:
        what = dict((k, t.lower()) for k, t, _d in KIND_ITEMS)[self.kind]
        if self._chain.points:
            return (f"Click the next point of the {what} · Enter or a double click ends · the first point closes it · "
                    f"Backspace: back · Esc drops it")
        return f"Click the first point of the {what} · Ctrl: no catching · Esc stops"

    def invoke(self, context, event):
        if _ws(context.scene) is None:
            self.report({"INFO"}, "Draw the walls first")
            return {"CANCELLED"}
        self._chain = V.MarkChain(self.kind)
        self._snaps = _Snaps()
        self._made = 0
        maker_window.say(self.words())
        return self.start_tool(context)

    def _preview(self, p=None) -> None:
        pts, closed = self._chain.preview(p)
        DR.DRAW["paths"] = V.mark_paths(self.kind, pts, closed)
        DR.DRAW["clicks"] = list(self._chain.points)

    def _finish(self, scene) -> None:
        ch = self._chain
        if not ch.ready():
            maker_window.say(f"A {self.kind if self.kind != 'hatch' else 'hatched area'} needs {ch.least()} points · "
                             + self.words(), bad=bool(ch.points))
            return
        kind, pts, settings = ch.result()
        try:
            kid = maker_workshop.add_marking(scene, kind, pts, **settings)
        except W.WorkshopError as e:
            maker_window.say(str(e) + " · " + self.words(), bad=True)
            return
        self._made += 1
        _push("Draw marking")
        maker_workshop.state(scene).pick = f"marking {kid}"
        self._chain = V.MarkChain(self.kind)
        DR.DRAW.update(paths=[], clicks=[])
        maker_window.say(f"Marking {kid} drawn{_problem(scene)} · " + self.words())

    def modal(self, context, event):
        scene = context.scene
        if self.gone() or _ws(scene) is None:
            return self.end(context, "FINISHED" if self._made else "CANCELLED")
        ch = self._chain
        if self.passes(event):
            return {"PASS_THROUGH"}
        if _undo_key(event):
            if ch.points:
                maker_window.say("Backspace takes the last point back; Esc drops this marking · " + self.words())
                return {"RUNNING_MODAL"}
            return {"PASS_THROUGH"}
        if self.stops(event):
            if ch.points:
                self._chain = V.MarkChain(self.kind)
                DR.DRAW.update(paths=[], clicks=[])
                maker_window.say("The marking was dropped · " + self.words())
                return {"RUNNING_MODAL"}
            return self.end(context, "FINISHED" if self._made else "CANCELLED")
        if event.type == "BACK_SPACE" and event.value == "PRESS":
            ch.back()
            self._preview()
            maker_window.say(self.words())
            return {"RUNNING_MODAL"}
        if event.type in {"RET", "NUMPAD_ENTER"} and event.value == "PRESS":
            self._finish(scene)
            return {"RUNNING_MODAL"}
        if event.type not in {"MOUSEMOVE", "LEFTMOUSE", "LEFT_CTRL", "RIGHT_CTRL"}:
            return {"RUNNING_MODAL"}
        f = self.floor(context, event)
        if f is None:
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" and not ch.points else {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            return {"RUNNING_MODAL"}
        p, r = f[:2], self.radius(f)
        s = self._snaps.get(scene, "", event.ctrl).snap(p, r)
        closes = ch.near_first(s.point, r)
        if event.type == "LEFTMOUSE" and event.value in ("PRESS", "DOUBLE_CLICK"):
            res = ch.click(s.point, r)
            if res in ("closed", "ended") or (event.value == "DOUBLE_CLICK" and ch.ready()):
                self._preview()
                self._finish(scene)
                return {"RUNNING_MODAL"}
            if res.startswith("refused"):
                maker_window.say(res.split(": ", 1)[-1].capitalize() + " · " + self.words(), bad=True)
                return {"RUNNING_MODAL"}
        self._preview(s.point)
        last = ch.points[-1] if ch.points else None
        label = _show(math.dist(last, s.point)) if last is not None else ""
        maker_window.say(self.words(), last, s.point, "Closes it" if closes else _words(s.kind), label)
        return {"RUNNING_MODAL"}


# ------------------------------------------------------------------------------------------- the page's tool row

ROW = (("fresing.ws_mezzanine", "Draw mezzanine", "MESH_PLANE"),
       ("fresing.ws_stair", "Add stair", "SORTSIZE"),
       ("fresing.ws_marking", "Draw marking", "IPO_LINEAR"))


def draw_row(layout):
    """The three tools in one row (for 0624b's page): Draw mezzanine, Add stair, Draw marking ▾ (the kind)."""
    row = layout.row(align=True)
    row.operator(ROW[0][0], text=ROW[0][1], icon=ROW[0][2])
    row.operator(ROW[1][0], text=ROW[1][1], icon=ROW[1][2])
    row.operator_menu_enum(ROW[2][0], "kind", text=ROW[2][1], icon=ROW[2][2])
    return row


CLASSES = (FRESING_OT_ws_mezzanine, FRESING_OT_ws_stair, FRESING_OT_ws_marking)
