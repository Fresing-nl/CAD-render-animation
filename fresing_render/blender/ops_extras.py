"""The bridges, quays, fences and gardens of a real place changed one by one (task 1015a): the buttons of the fold "Bridges,
quays, fences, gardens" on the page Real place (``ui_extras.py``). Drawing and the changes themselves: ``maker_extras.py``.

A click in the view picks a piece (``pick``: the piece under the mouse, a garden by its lawn too); **Change…** opens a small form
with what that kind has; Remove takes it away. Each is one undo step. The picked piece is this session's (``ops_real_place.S``)."""

from __future__ import annotations

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty

from ..core import area_pieces as A
from ..core import barrier_kinds as BK
from ..core import extra_pieces as X
from ..core import fence_rules
from ..core import terrain as T
from ..core.words import plural
from . import maker_extras as MX
from . import maker_terrain as MT
from . import maker_window
from . import ops_real_place as OP
from . import units_fields



def _kinds(plain: bool) -> list:
    """The kinds of fences, walls and hedges for a list, under three headings; ``plain``: with the two of the page Yard & park."""
    out = []
    for family, name in (("fence", "Fences"), ("wall", "Walls"), ("hedge", "Hedges")):
        out.append(("", name, ""))
        out += [(k.id, k.name, k.about) for k in BK.kinds().values() if k.family == family]
        if family == "fence" and plain:
            out += [("mesh", "Wire fence, plain", "Steel mesh between posts, as on the page Yard & park"),
                    ("palisade", "Steel fence, plain", "Upright steel bars, as on the page Yard & park")]
    return out


FREE_WALLS = ("brick", "brick_english", "brick_flemish", "rendered", "concrete", "dry_stone", "gabion")
STYLES = _kinds(True)
EDGES = [*_kinds(False), ("none", "Open", "No hedge or fence")]


def picked(scene):
    """The picked piece, or None (it may have gone)."""
    pid = OP.state(scene).get("piece")
    t = MT.current(scene) if pid else None
    st = t.stamp(pid) if t is not None else None
    return st if isinstance(st, X.DRAWN) and _line_of(st) == OP.state(scene).get("piece_at") else None


def _line_of(st) -> tuple:
    """Where a piece lies: the numbers start again with every place, so its name alone may be another piece."""
    return tuple(getattr(st, "outline", None) or st.points)


def select(scene, pid: str) -> None:
    t = MT.current(scene)
    st = t.stamp(pid) if t is not None and pid else None
    OP.state(scene).update(piece=pid, piece_at=_line_of(st) if st is not None else None)


def pick(scene, origin, way) -> str:
    """The piece a ray meets first ("" = none): what is drawn, else the garden whose lawn it is."""
    from mathutils import Vector
    t = MT.current(scene)
    if t is None:
        return ""
    o, d = np.array(origin, float), np.array(way, float)
    d /= max(float(np.linalg.norm(d)), 1e-12)
    ground = t.ray(tuple(o), tuple(d))
    far = float(np.linalg.norm(np.array(ground[:3], float) - o)) + 0.5 if ground is not None else np.inf
    best = (far, "")
    with np.errstate(divide="ignore", invalid="ignore"):
        for ob in MX.objects(scene):
            if not len(ob.data.vertices):
                continue
            at = np.array(ob.location, float)
            box = np.array(ob.bound_box, float)
            lo, hi = (box.min(0) + at - 0.05 - o) / d, (box.max(0) + at + 0.05 - o) / d
            near, end = np.nanmax(np.minimum(lo, hi)), np.nanmin(np.maximum(lo, hi))
            if near > end or end < 0 or near > best[0]:
                continue
            hit, p, _n, _f = ob.ray_cast(Vector(o - at), Vector(d))
            if hit:
                far = float(np.linalg.norm(np.array(p) + at - o))
                if far < best[0]:
                    best = (far, str(ob[MX.TAG]))
    if best[1] or ground is None:
        return best[1]
    x, y = np.array([ground[0]]), np.array([ground[1]])
    return next((st.id for st in MX.pieces(scene) if isinstance(st, X.Garden) and X._inside(x, y, st.outline)[0]), "")


def restyle(scene, pid: str, style: str, height: float, **more) -> None:
    """A fence, wall or hedge made another one along the same line, with the same gates and the same name. ``more``: ``age`` and
    ``season`` (not of a plain wire or steel fence)."""
    st = MT.current(scene).stamp(pid)
    want = A.Fence if style in A.FENCES else X.Barrier
    if want is A.Fence:
        more = {}
    if isinstance(st, want):
        MX.change(scene, pid, style=style, height=height, **more)
        return
    new = want(points=st.points, closed=st.closed, style=style, height=height, gates=st.gates, id=st.id, **more)
    T._checked(new)

    def swap(t):
        k = next(i for i, s in enumerate(t.stamps) if s is st)
        t.stamps[k] = new
        new.on_ground(t)
        t.refresh_areas([*st.areas(), *new.areas()])
    MX._change(scene, swap)


def _undo(words: str) -> None:
    from . import ops_panels
    ops_panels.undo_step(words)


class FRESING_OT_extra_pick(OP._Op, bpy.types.Operator):
    """Click a bridge, quay, jetty, fence, wall, hedge or garden in the view: then it can be changed or removed here. Click another one, or Esc to end"""
    bl_idname = "fresing.extra_pick"
    bl_label = "Click a piece in the view"
    RUNNING = {"op": None}

    def invoke(self, context, event):
        area = maker_window.area_of(maker_window.window())
        if self.RUNNING["op"] is not None or area is None or not MX.objects(context.scene):
            return {"CANCELLED"}
        self._area, self._scene = area, context.scene
        self.RUNNING["op"] = True
        OP.hide_picture(context.scene)
        maker_window.say("Click a bridge, quay, fence, hedge or garden · Esc ends")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _over(self) -> set:
        self.RUNNING["op"] = None
        maker_window.done()
        return {"FINISHED"}

    def cancel(self, context):
        self.RUNNING["op"] = None

    def modal(self, context, event):
        try:
            if maker_window.window() is None or not self._area.spaces or context.scene != self._scene:
                return self._over()
        except ReferenceError:
            return self._over()
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            return self._over()
        if event.type != "LEFTMOUSE" or event.value != "PRESS":
            return {"PASS_THROUGH"}
        ray = OP.ray_at(self._area, event)
        if ray is None:
            return {"PASS_THROUGH"}
        pid = pick(self._scene, *ray)
        if pid:
            select(self._scene, pid)
            maker_window.say(f"{X.words(picked(self._scene))} picked: Change… or Remove on the page · Esc ends")
        else:
            maker_window.say("Nothing of these there · click a bridge, quay, fence, hedge or garden · Esc ends", bad=True)
        maker_window.redraw()
        return {"RUNNING_MODAL"}


class _Piece(OP._Op):
    @classmethod
    def poll(cls, context):
        return context.scene is not None and picked(context.scene) is not None


def _stock(self, context):
    if self.stock in fence_rules.STOCK:
        self.board, self.thickness, self.gap = fence_rules.STOCK[self.stock]
        self.height = 1.8
    elif self.stock != "free":
        self.height = float(self.stock)


class FRESING_OT_extra_change(_Piece, bpy.types.Operator):
    """Opens a small form with what the picked piece has: a fence's kind and height, a quay's bollards, a bridge's railing, a garden's hedge, path and shed. OK changes it; Ctrl+Z takes it back"""
    bl_idname = "fresing.extra_change"
    bl_label = "Change…"
    fr_form = "popup"      # choices of one piece
    style: EnumProperty(name="Kind", items=STYLES, options={"SKIP_SAVE"},
                        description="What it is made of. Its line and its gates stay")
    edge: EnumProperty(name="Edge", items=EDGES,
                       options={"SKIP_SAVE"}, description="What stands round the garden")
    height: FloatProperty(name="Height", min=0.3, max=5.0, default=1.4, subtype="DISTANCE", unit="LENGTH", options={"SKIP_SAVE"},
                                                description="How high it stands over the ground")
    age: FloatProperty(name="Age", min=0.0, max=1.0, default=BK.AGE, subtype="FACTOR", options={"SKIP_SAVE"},
                       description="0 is new. Higher: grey wood, rust and moss, a leaning post, a board off, a hedge with holes. 1 is neglected")
    stock: EnumProperty(name="Start with", options={"SKIP_SAVE"}, update=_stock, default="free",
                        description="Fill in a standard size first. You can then change any measurement",
                        items=[("pine", "140 × 18 mm", "Boards with a 10 mm gap, fence 1.8 m high"),
                               ("hardwood", "145 × 16 mm", "Boards with a 6 mm gap, fence 1.8 m high"),
                               ("1.2", "1.2 m high", "Start at a low fence height"),
                               ("1.5", "1.5 m high", "Start at shoulder height"),
                               ("1.8", "1.8 m high", "Start at a privacy fence height"),
                               ("free", "Own sizes", "Keep the measurements shown below")])
    board: FloatProperty(name="Plank width", min=.070, max=.200, default=.14, options={"SKIP_SAVE"},
                         description="Width across a single plank. The last plank is cut to fit")
    thickness: FloatProperty(name="Plank thickness", min=.012, max=.028, default=.018, options={"SKIP_SAVE"},
                             description="Thickness of each plank, also on the gate")
    gap: FloatProperty(name="Gap", min=0., max=.06, default=.01, options={"SKIP_SAVE"},
                       description="Clear space between planks on the same face. Use zero to close the joints")
    width: FloatProperty(name="Overall width", min=0., max=5., default=0., options={"SKIP_SAVE"},
                         description="Width of the hedge or wall. Zero uses the usual width for its kind")
    top: EnumProperty(name="Board top", options={"SKIP_SAVE"}, description="Cut the board heads on the fence and its gate",
                      items=[(k, k.replace("_", " ").capitalize(), "Use the same finish on the gate") for k in fence_rules.TOPS])
    layout_face: EnumProperty(name="Boards", options={"SKIP_SAVE"}, description="How planks cover the rails or posts",
                              items=[("single", "One face", "One layer with the gap you choose"),
                                     ("overlap", "Overlapping", "Alternate boards cover the joint by 19 mm"),
                                     ("both", "Both sides", "Stagger the planks on the reverse face")])
    post: EnumProperty(name="Posts", options={"SKIP_SAVE"}, description="What holds up the fence and its gate",
                       items=[("wood", "Wood", "Sawn timber"), ("concrete", "Concrete", "Precast posts"),
                              ("steel", "Steel", "Coated square steel posts")])
    cut: EnumProperty(name="Last cut", options={"SKIP_SAVE"}, description="How far the hedge has grown since trimming",
                      items=[("usual", "Usual for this hedge", "Follow its kind and age"),
                             ("trimmed", "Just trimmed", "A short, even surface"),
                             ("last", "Last year", "A season of new shoots"),
                             ("grown", "Grown out", "Long shoots and an uneven top"),
                             ("broken", "Gaps and dead wood", "Leave a gap beside dead stems and expose the wire"),
                             ("square", "Square", "Flat top with tight shoulders"),
                             ("round", "Round", "Cut a curved crown"),
                             ("high", "High", "Taper the sides to a narrow top at the chosen height"),
                             ("wild", "Wild", "Let long shoots spread out")])
    wire: BoolProperty(name="Post and wire inside", options={"SKIP_SAVE"},
                       description="Run three wires through the hedge. Mixed and broken hedges already have them")
    season: EnumProperty(name="Season", default="scene",
                         items=[("scene", "Scene month", "Follow the month in Weather & time"), ("summer", "Summer", "Leaves on every hedge"),
                                               ("winter", "Winter", "Beech turns brown, hawthorn and flowering hedges stand bare")],
                         options={"SKIP_SAVE"}, description="Follow the month under Real sun for this place or keep this hedge in one season")
    railing: BoolProperty(name="Railing", options={"SKIP_SAVE"}, description="A steel railing along both sides")
    depth: FloatProperty(name="Deck depth", min=0.1, max=5.0, default=1.0, subtype="DISTANCE", unit="LENGTH", options={"SKIP_SAVE"},
                                               description="How deep the deck is at least. Over wide spans it is deeper by itself")
    bollards: BoolProperty(name="Bollards", options={"SKIP_SAVE"}, description="Cast steel bollards along the edge to moor at")
    fenders: BoolProperty(name="Fenders", options={"SKIP_SAVE"}, description="Rubber fenders on the wall")
    ladders: BoolProperty(name="Ladders", options={"SKIP_SAVE"}, description="Ladders down to the water")
    path: BoolProperty(name="Path to the door", options={"SKIP_SAVE"}, description="Slabs from the street to the front door. Off takes them away")
    shed: BoolProperty(name="Shed", options={"SKIP_SAVE"}, description="A small wooden shed at the back. Off takes it away")

    def invoke(self, context, event):
        st = picked(context.scene)
        for k in ("height", "railing", "depth", "age", "season"):
            if hasattr(st, k):
                setattr(self, k, getattr(st, k))
        for k, v in getattr(st, "details", {}).items():
            setattr(self, "layout_face" if k == "layout" else k, v)
        if isinstance(st, (X.Garden, X.Barrier)):
            self.width = st.width
        if isinstance(st, X.Garden):
            self.edge, self.path, self.shed = st.style, bool(st.path), bool(st.shed)
        elif isinstance(st, (A.Fence, X.Barrier)):
            self.style = st.style
        for k in ("bollards", "fenders", "ladders"):
            if isinstance(st, A.Quay):
                setattr(self, k, getattr(st, k) > 0)
        return context.window_manager.invoke_props_dialog(self, width=300, title=X.words(st), confirm_text="Change it")

    def draw(self, context):
        col, st = self.layout.column(), picked(context.scene)
        if st is None:
            return
        kind = BK.kinds().get(self.edge if isinstance(st, X.Garden) else self.style)
        for k in fields(st):
            if k == "season" and (not kind or kind.family != "hedge"):
                continue
            if k == "height" and kind and kind.id in ("wood", "boards_lying"):
                col.prop(self, "stock")
            units_fields.prop(col, self, k)
            if k == "height" and kind:
                if kind.id in ("wood", "boards_lying"):
                    if kind.id == "wood":
                        col.prop(self, "top")
                    for key in ("layout_face", "post", "board", "thickness", "gap"):
                        if key != "gap" or self.layout_face != "overlap":
                            units_fields.prop(col, self, key)
                elif kind.family == "hedge" or kind.id in FREE_WALLS:
                    units_fields.prop(col, self, "width")
                if kind.family == "hedge":
                    col.prop(self, "cut")
                    if self.cut != "broken" and kind.id != "mixed":
                        col.prop(self, "wire")

    def execute(self, context):
        scene = context.scene
        st = picked(scene)
        if st is None:
            return {"CANCELLED"}
        try:
            if isinstance(st, (A.Fence, X.Barrier, X.Garden)):
                style = self.edge if isinstance(st, X.Garden) else self.style
                kind = BK.kinds().get(style)
                limit = 3.5 if kind and kind.family == "hedge" else 2.4
                # A surveyed city wall can be higher. Keep its known height when editing another field.
                if (style != st.style or abs(self.height - st.height) > .00001) and not .4 - 1e-6 <= self.height <= limit + 1e-6:
                    from ..core import units
                    raise ValueError(f"Choose a height between {units.show(.4, 'distance')} and {units.show(limit, 'distance')}")
                details = {}
                width = getattr(st, "width", 0.) if st.style == style else 0.
                if style in ("wood", "boards_lying"):
                    details = dict(board=self.board, thickness=self.thickness, gap=self.gap, layout=self.layout_face, post=self.post)
                    if style == "wood":
                        details["top"] = self.top
                elif kind and (kind.family == "hedge" or kind.id in FREE_WALLS):
                    if kind.family == "hedge":
                        details = dict(cut=self.cut, wire=self.wire)
                    width = self.width
                    if 0 < width < .10 - 1e-6:
                        from ..core import units
                        raise ValueError(f"Use zero for the usual width or at least {units.show(.1, 'distance')}")
                opts = dict(age=self.age, season=self.season, width=width, details=details)
            if isinstance(st, (A.Fence, X.Barrier)):
                restyle(scene, st.id, self.style, self.height, **opts)
            elif isinstance(st, X.Garden):
                MX.change(scene, st.id, style=self.edge, height=self.height, **opts, path=st.path if self.path else (),
                          shed=st.shed if self.shed else ())
            elif isinstance(st, A.Quay):
                far = {"bollards": 20.0, "fenders": 10.0, "ladders": 30.0}
                MX.change(scene, st.id, **{k: (getattr(st, k) or far[k]) if getattr(self, k) else 0.0 for k in far})
            elif isinstance(st, X.Bridge):
                MX.change(scene, st.id, railing=self.railing, depth=self.depth)
        except (T.TerrainError, ValueError) as ex:
            self.report({"WARNING"}, str(ex))
            return {"CANCELLED"}
        _undo("Change a piece of the place")
        return {"FINISHED"}


units_fields.twins(FRESING_OT_extra_change, "distance", None, "height", "depth", "width")
units_fields.twins(FRESING_OT_extra_change, "size", None, "board", "thickness", "gap")


def fields(st) -> tuple:
    """What of the form a piece has ("()" = it can only be removed)."""
    if isinstance(st, (A.Fence, X.Barrier)):
        return ("style", "height", "age", "season")
    if isinstance(st, X.Garden):
        return ("edge", "height", "age", "season", *(("path",) if st.path else ()), *(("shed",) if st.shed else ()))
    if isinstance(st, A.Quay):
        return ("bollards", "fenders", "ladders")
    return ("railing", "depth") if isinstance(st, X.Bridge) else ()


class FRESING_OT_extra_remove(_Piece, bpy.types.Operator):
    """Takes the picked piece away; the ground under it is as it was. Ctrl+Z brings it back"""
    bl_idname = "fresing.extra_remove"
    bl_label = "Remove"

    def execute(self, context):
        MX.remove(context.scene, picked(context.scene).id)
        OP.state(context.scene)["piece"] = ""
        _undo("Remove a piece of the place")
        return {"FINISHED"}


class FRESING_OT_extra_no_gardens(OP._Op, bpy.types.Operator):
    """Takes every garden of the place away: hedges, paths and sheds. The houses stay. Ctrl+Z brings them back"""
    bl_idname = "fresing.extra_no_gardens"
    bl_label = "Remove all gardens"

    @classmethod
    def poll(cls, context):
        return context.scene is not None and MT.collection(context.scene) is not None

    def execute(self, context):
        n = MX.remove_gardens(context.scene)
        if not n:
            self.report({"INFO"}, "There are no gardens here")
            return {"CANCELLED"}
        _undo("Remove the gardens")
        self.report({"INFO"}, f"{plural(n, 'garden')} removed")
        return {"FINISHED"}


# ------------------------------------------------------------------------- the invented village (tour, PC check, pictures)

def test_camera(scene, name: str):
    """Over the back gardens of the invented village, the houses behind them."""
    from mathutils import Vector
    from . import cameras
    t = MT.current(scene)
    a, b = GARDENS_FROM, GARDENS_TO
    cam = cameras.add_camera(scene, "HIGH", 32.0, name)
    at, to = Vector((*a, t.height(*a) + 9.0)), Vector((*b, t.height(*b) + 0.8))
    cam.matrix_world = (to - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.matrix_world.translation = at
    return cam


def check_test(scene) -> str:
    """The invented village's pieces in numbers; raises when they are not there."""
    g = [s for s in MX.pieces(scene) if isinstance(s, X.Garden)]
    drawn = {str(o[MX.TAG]) for o in MX.objects(scene) if len(o.data.polygons)}
    if len(g) < 20 or any(s.id not in drawn for s in g):
        raise RuntimeError(f"{plural(len(g), 'garden')}, {len(drawn)} pieces drawn: the village has more")
    return f"{plural(len(g), 'garden')}, {sum(bool(s.shed) for s in g)} with a shed"


GARDENS_FROM, GARDENS_TO = (-66.0, -122.0), (-32.0, -88.0)      # a row of brick houses, its back gardens in front

MAKER_PROPS = {
    "place_gardens": BoolProperty(
        name="Gardens behind the houses", default=True,
        description="Behind houses that stand alone or in a row: a lawn with a hedge or a low fence, a path to the door, now and then a "
                    "shed. A guess, the map does not say it. None in harbours and industry. Counts at the next Make"),
}

CLASSES = (FRESING_OT_extra_pick, FRESING_OT_extra_change, FRESING_OT_extra_remove, FRESING_OT_extra_no_gardens)
