"""The Outdoor tab's **Railway tracks** step: its buttons, its click tools and the page's fields (task 0904c). What a change does is
``maker_rails.py`` and ``core/rail_draw.py``; the page is ``ui_maker_rails.py``, taking hold of a track in the view ``maker_rails_view.py``.

**Drawing** (``fresing.rail_draw``): a click per point; from the second click on the real track lies there. A click on a track's free end
goes on from it, one along a track makes a turnout there; ending on a track ends the drawing; two tracks side by side get a crossover from
one click on each. The first click again closes a ring. Enter ends it, Backspace takes the last click back, Esc drops it, a second Esc
stops. The whole track is worked out again from the net before it with every click, so it does not matter which way it came about.
**Yard…** (``fresing.rail_yard``): a click on the track where it begins, a second one for its side, direction and length.

**Undo** as the roads' tool: one step per finished track, none while it is half drawn (Ctrl+Z is swallowed then)."""

from __future__ import annotations

import math

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty

from ..core import rail_country as RC
from ..core.vehicles import city_fleet as CF
from ..core import rail_draw as D
from ..core import rail_net as N
from ..core import rail_offer as O
from ..core import rail_types as T
from ..core import terrain as TT
from ..core import units
from ..core.rail_line import RailError
from ..core.words import plural
from . import maker_rails as W
from . import maker_window
from . import ops_maker_water as OW
from . import rails, units_fields

LIFT = 0.15                      # m the light form stands over the rails
CLOSE_PX = 12                    # the mouse this near the first click closes the ring; this near a track it is on it
YARD_LONG = 200.0                # m of a yard when Enter ends it instead of a click
WORDS = "Click along the track · on another track: a turnout there · on its end: goes on from it · Enter ends it · Backspace: back · Esc stops"
YARD = ("Click the track the yard leaves, where it begins · Esc stops", "Move along the track to the yard's side for its length and click · Enter: "
        f"{YARD_LONG:.0f} m · Esc: another place")
WAITING = "Draw a track first: the yard branches off it"
ERRORS = (RailError, TT.TerrainError)

SAID = {"text": "", "bad": False}
FORM = {"group": "yard", "kind": "", "count": 1, "apart": 0.0, "tracks": 5, "both": False}      # what the next track is: not saved
LIGHT = {"lines": [], "dots": [], "bad": False}      # drawn by maker_rails_view: [(points, …)] in the world
_CACHE: dict = {}

AGE_ITEMS = [("NEW", "New", "Laid last year: clean stones, no rust but on the rails' sides"),
             ("SLIGHT", "Used", "A few years old"),
             ("WORN", "Old", "Decades old: rust, oil, weeds between the sleepers, sleepers not quite straight")]
STONE_ITEMS = [("grey", "Grey", "Grey stones"), ("basalt", "Dark", "Dark basalt, as in Germany"), ("red", "Brown", "Brown stones, rusty from years of trains"),
               ("pale", "Pale", "Pale limestone"), ("ochre", "Red", "Stones red with iron dust, as beside ore trains")]
SURFACE_ITEMS = [("panels", "Slabs", "Concrete slabs between and beside the rails"), ("asphalt", "Asphalt", "Asphalt up to the rails")]
GROUP_ITEMS = [(g.id, g.name, g.words, n) for n, g in enumerate(O.GROUPS.values())]
GROUP_IDS = [g.id for g in O.GROUPS.values()]
KIND_IDS = list(T.TYPES)                             # (an enum's number = its place here)
COUNTRY_IDS = list(T.COUNTRIES)
ROW_IDS = list(T.POINTS)


def _show(v: float) -> str:
    """A length in the user's unit, whole metres (feet) from 20 on."""
    return units.show(v, "distance", mdec=0 if abs(v) >= 20.0 else 1)


# --------------------------------------------------------------------------------------------------------------------
# what is there, what is picked, what was said

def say(text: str, bad: bool = False) -> None:
    SAID.update(text=" ".join(str(text).split()), bad=bool(bad))


def picked(scene) -> str:
    """The picked track's, turnout's, crossing's or bridge's id, "" when there is none (or it went)."""
    i = scene.fresing.maker.rail_pick
    net = rails.net(scene) if i else None
    return i if net is not None and any(x.id == i for x in (*net.tracks, *net.points, *net.works)) else ""


def track(scene):
    """The picked track (``rail_net.Track``), or None."""
    i = picked(scene)
    return next((t for t in rails.net(scene).tracks if t.id == i), None) if i else None


def node(scene):
    """The picked turnout or crossing (``rail_net.Points``), or None."""
    i = picked(scene)
    return next((p for p in rails.net(scene).points if p.id == i), None) if i else None


def pick(scene, i: str, point: int | None = None) -> None:
    mk = scene.fresing.maker
    if mk.rail_pick != i:
        mk.rail_pick = i
        point = 0 if point is None else point
    if point is not None and mk.rail_point != point + 1:
        mk.rail_point = point + 1


def name(net, i: str) -> str:
    return D._name(net, i)


def point_of(scene) -> int:
    """The picked track's point the page shows (0 = the first)."""
    t = track(scene)
    return min(max(scene.fresing.maker.rail_point - 1, 0), max(len(t.points) - 1, 0)) if t else 0


def point_metre(scene) -> float:
    """Where along the picked track its shown point lies."""
    t = track(scene)
    if t is None:
        return 0.0
    hs = [h for h in D.handles(W.worked(scene), t.id) if h.what == "point"]
    return hs[point_of(scene)].m if hs else 0.0


def label(w, x) -> str:
    """One row of the list: "Track 2 · Yard · 240 m · beside Track 1"; "Turnout 1 · Track 1 to Track 2"; "Crossing 1 · Track 1, Track 3"."""
    net = w.net
    if isinstance(x, N.Track):
        words = f"{x.name or x.id} · {O.GROUPS[O.group_of(x.use, w.tracks[x.id].type.id)].name} · {_show(w.tracks[x.id].length)}"
        return words + (f" · beside {name(net, x.beside[0])}" if x.beside else "")
    if x.other:
        return f"{x.name or x.id} · {name(net, x.on)}, {name(net, x.other)}"
    to = [t for t in net.tracks if x.id in (D._node_of(t.start), D._node_of(t.end))]
    return f"{x.name or x.id} · {name(net, x.on)}" + (f" to {name(net, to[0].id)}" if to else "")


def problems(scene, i: str = "") -> list:
    """What does not fit (``rail_net.Problem``) about ``i``, or about all tracks."""
    w = rails.worked(scene)
    if w is None:
        return []
    from . import maker_rail_works as K
    if any(k.id == i for k in w.net.works):
        key = (rails.text(scene), i)                       # (what lies under a bridge changes without the tracks: asked again with every change of them)
        if _CACHE.get("key") != key:
            _CACHE.update(key=key, work=K.problems(scene, i))
        return _CACHE["work"]
    if not i:
        return w.problems
    if _CACHE.get("w") is not w:
        _CACHE.clear()
        _CACHE["w"] = w
    if i not in _CACHE:
        _CACHE[i] = D.problems(w, i)
    return _CACHE[i]


def want(scene, floor: bool = False) -> D.Want:
    """What the page's form asks for."""
    g = O.GROUPS[FORM["group"]]
    return D.Want(g.use, kind_of(scene), int(FORM["count"]), float(FORM["apart"]), floor)


def kind_of(scene) -> str:
    """The form's kind: the chosen one while it is offered, else the usual one."""
    g = O.GROUPS[FORM["group"]]
    return FORM["kind"] if FORM["kind"] in g.types else O.usual(g.id, W.country(scene))


# --------------------------------------------------------------------------------------------------------------------
# the page's fields: read from the net and written to it, nothing kept twice

def _get(scene, what: str, default):
    t = track(scene)
    if what in ("row",):
        p = node(scene)
        return ROW_IDS.index(p.row) if p is not None else default
    if t is None:
        return default
    w = W.worked(scene)
    laid = w.tracks[t.id]
    if what == "group":
        return GROUP_IDS.index(O.group_of(t.use, laid.type.id))
    if what == "kind":
        return KIND_IDS.index(laid.type.id)
    if what == "radius":
        return float(D.radius_of(w, t.id, point_of(scene))[0])
    if what == "height":
        return float(laid.height(point_metre(scene))[0])
    if what == "follow":
        return bool(t.follow)
    if what == "apart":
        return abs(float(t.beside[1])) if t.beside else default
    look = rails.look(scene, t.id)
    if what in ("age", "stones", "surface"):
        items = {"age": AGE_ITEMS, "stones": STONE_ITEMS, "surface": SURFACE_ITEMS}[what]
        return [i[0] for i in items].index(getattr(look, what))
    return float(getattr(look, what)) * 100.0


def _set(scene, what: str, value) -> None:
    """A field changed on the page: the change, or its refusal on the message row. Blender pushes the undo step."""
    t, p = track(scene), node(scene)
    if (p if what == "row" else t) is None or _get(scene, what, value) == value:
        return
    try:
        if what == "row":
            W.set_row(scene, p.id, ROW_IDS[int(value)])
        elif what == "group":
            g = O.GROUPS[GROUP_IDS[int(value)]]
            now = W.worked(scene).tracks[t.id].type.id
            W.set_kind(scene, t.id, g.use, now if now in g.types else O.usual(g.id, W.country(scene)))
        elif what == "kind":
            W.set_kind(scene, t.id, t.use, KIND_IDS[int(value)])
        elif what == "radius":
            W.set_radius(scene, t.id, point_of(scene), round(float(value), 3))
        elif what == "height":
            W.set_height(scene, t.id, point_metre(scene), round(float(value), 4))
        elif what == "follow":
            W.set_follow(scene, t.id, bool(value))
        elif what == "apart":
            W.set_apart(scene, t.id, round(float(value), 3))
        elif what in ("age", "stones", "surface"):
            items = {"age": AGE_ITEMS, "stones": STONE_ITEMS, "surface": SURFACE_ITEMS}[what]
            W.set_look(scene, t.id, **{what: items[int(value)][0]})
        else:
            W.set_look(scene, t.id, **{what: round(float(value) / 100.0, 4)})
        say("")
    except ERRORS as exc:
        say(str(exc), bad=True)
    maker_window.redraw()


def _of(what: str, default):
    return {"get": lambda self: _get(self.id_data, what, default), "set": lambda self, v: _set(self.id_data, what, v)}


def _form(key: str, ids=None):
    """A field of the next track's form (kept here, not in the project)."""
    def get(self):
        return ids.index(FORM[key]) if ids else FORM[key]

    def put(self, v):
        FORM[key] = ids[int(v)] if ids else v
    return {"get": get, "set": put}


_ITEMS: dict = {}                    # Blender does not keep an enum's words: they live here


def kind_items(group: str, country: str) -> list:
    from . import ui_maker_rails
    key = (group, country)
    if key not in _ITEMS:
        _ITEMS[key] = [(k.type, k.name, k.words, ui_maker_rails.picture(k.type), KIND_IDS.index(k.type)) for k in O.of_group(group, country)]
    return _ITEMS[key]


def _new_kinds(self, _context):
    return kind_items(FORM["group"], W.country(self.id_data))


def _own_kinds(self, _context):
    t = track(self.id_data)
    if t is None:
        return kind_items("yard", "NL")
    return kind_items(O.group_of(t.use, W.worked(self.id_data).tracks[t.id].type.id), W.country(self.id_data))


def _rows(self, _context):
    """The turnouts (or crossings) the picked one can become: those of the country, the plain ones, the one it is."""
    p = node(self.id_data)
    if p is None:
        return [("1:9", "–", "", 0)]
    key = ("rows", p.row, W.country(self.id_data))
    if key not in _ITEMS:
        now = T.POINTS[p.row]
        group = D.GROUP_CROSS if now.shape in D.GROUP_CROSS else (now.shape,)
        head = {"GB": "UK "}.get(key[2], key[2] + " ")
        _ITEMS[key] = [(r.id, r.words, "Another one in its place: the ways part where they parted", ROW_IDS.index(r.id)) for r in T.POINTS.values()
                       if r.shape in group and r.street == now.street and (r.id == p.row or r.id.startswith(head) or r.id[:3] not in ("NL ", "UK ", "US "))]
    return _ITEMS[key]


def _kind_get(self) -> int:
    return KIND_IDS.index(kind_of(self.id_data))


def _kind_set(self, v) -> None:
    FORM["kind"] = KIND_IDS[int(v)]


def _country_get(self) -> int:
    return COUNTRY_IDS.index(W.country(self.id_data))


def _country_set(self, v) -> None:
    try:
        W.set_country(self.id_data, COUNTRY_IDS[int(v)])
        say("")
    except ERRORS as exc:
        say(str(exc), bad=True)
    maker_window.redraw()


def _equipment(key, name, pairs, words):
    pairs = [("keep", "Keep current"), ("auto", "From the place"), *pairs]
    items = [(i, n, words, j) for j, (i, n) in enumerate(pairs)]
    FORM[key] = "keep"
    return EnumProperty(name=name, items=items, **_form(key, [i for i, n in pairs]), description=words)


def _fleet(use):
    return _equipment(use, "Train", [(i, f.name) for i, f in CF.FLEETS.items() if f.use == use],
                      "The train for Random and the platform edge. All lines changes trains of this kind only")


MAKER_PROPS = {
    "rail_equipment": _equipment("style", "Line equipment", RC.COUNTRIES.items(),
                                  "Which country supplies signals, signs, platforms and the usual power supply"),
    "rail_fleet_metro": _fleet("metro"),
    "rail_fleet_tram": _fleet("tram"),
    "rail_pick": StringProperty(name="Track", default="", description="The railway track, turnout or crossing whose settings are shown"),
    "rail_point": IntProperty(name="Point", default=1, min=1, max=1000, description="Which of the track's points: its bend and height are shown under it"),
    # the next track (not saved)
    "rail_new_group": EnumProperty(name="What it is for", items=GROUP_ITEMS, **_form("group", GROUP_IDS),
                                   description="What the track is for. It decides how wide its bends are, how steep it may be and which kinds are offered"),
    "rail_new_kind": EnumProperty(name="Kind of track", items=_new_kinds, get=_kind_get, set=_kind_set,
                                  description="Click the picture to see every kind for this use; the usual one of the country comes first"),
    "rail_country": EnumProperty(name="Country", items=[(c.id or "PLAIN", c.words, "Its usual kinds of track, turnouts and distances" if c.id else
                                                         "Plain kinds of no country", n) for n, c in enumerate(T.COUNTRIES.values())],
                                 get=_country_get, set=_country_set,
                                 description="Whose usual kinds of track and turnouts are taken. Tracks with a kind of their own keep it"),
    "rail_new_count": IntProperty(name="Tracks side by side", min=1, max=20, **_form("count"),
                                  description="How many tracks one drawing lays beside each other. The others follow the one you draw"),
    "rail_new_apart": units_fields.shown_in(FloatProperty(
        name="Distance", min=0.0, max=100.0, subtype="DISTANCE", unit="LENGTH", precision=2, **_form("apart"),
        description="From the middle of one track to the next. 0 takes the usual distance for what the track is for"), "distance"),
    "rail_yard_tracks": IntProperty(name="Tracks in the yard", min=1, max=40, **_form("tracks"), description="How many tracks the yard gets beside the one it leaves"),
    "rail_yard_both": BoolProperty(name="Open at both ends", **_form("both"),
                                   description="Ticked: the yard's tracks lead back into the track at the far end too. Off: they end at buffer stops"),
    # the picked track
    "rail_group": EnumProperty(name="What it is for", items=GROUP_ITEMS, **_of("group", 0),
                               description="What this track is for. It decides how wide its bends are, how steep it may be and which kinds are offered"),
    "rail_kind": EnumProperty(name="Kind of track", items=_own_kinds, **_of("kind", 0),
                              description="Another kind of track in the same place. Tracks beside it that were alike change too"),
    "rail_radius": units_fields.shown_in(FloatProperty(
        name="Bend's radius", min=0.0, max=100000.0, subtype="DISTANCE", unit="LENGTH", precision=0, **_of("radius", 0.0),
        description="How wide the bend at this point is. 0 lets the app choose one that fits what the track is for"), "distance"),
    "rail_height": units_fields.shown_in(FloatProperty(
        name="Height", min=-10000.0, max=10000.0, subtype="DISTANCE", unit="LENGTH", precision=2, **_of("height", 0.0),
        description="The height of the rails' tops at this point. Typing one lifts or lowers the track there, as gently as trains need it, and "
                    "Follow the ground goes off"), "distance"),
    "rail_follow": BoolProperty(name="Follow the ground", **_of("follow", True),
                                description="Ticked: the track is laid over the ground again when you change it, as gently as trains need it. It goes off when you type a height"),
    "rail_apart": units_fields.shown_in(FloatProperty(
        name="Distance", min=0.5, max=100.0, subtype="DISTANCE", unit="LENGTH", precision=2, **_of("apart", 4.0),
        description="From the middle of this track to the one it lies beside"), "distance"),
    "rail_age": EnumProperty(name="Age", items=AGE_ITEMS, **_of("age", 1), description="How old the track looks"),
    "rail_use": FloatProperty(name="Trains", min=0.0, max=100.0, precision=0, subtype="PERCENTAGE", **_of("use", 50.0),
                              description="How often a train runs: 0 leaves the rails rusty, 100 gives them a broad bright band on top"),
    "rail_dirt": FloatProperty(name="Oil and dirt", min=0.0, max=100.0, precision=0, subtype="PERCENTAGE", **_of("dirt", 0.0),
                               description="How much oil and sand lies between the rails"),
    "rail_weeds": FloatProperty(name="Weeds", min=0.0, max=100.0, precision=0, subtype="PERCENTAGE", **_of("weeds", 0.0),
                                description="How many weeds grow between the sleepers"),
    "rail_stones": EnumProperty(name="Stones", items=STONE_ITEMS, **_of("stones", 0), description="The colour of the stones the sleepers lie in"),
    "rail_surface": EnumProperty(name="Paving", items=SURFACE_ITEMS, **_of("surface", 0), description="What lies between the rails of a track in a street or a yard"),
    "rail_row": EnumProperty(name="Turnout", items=_rows, **_of("row", 0),
                             description="Which turnout or crossing lies here. A flatter one is longer and lets trains run faster"),
}


# --------------------------------------------------------------------------------------------------------------------
# the page's buttons

class _Do:
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        try:
            say(self.work(context.scene) or "")
        except ERRORS as exc:
            say(str(exc), bad=True)
            self.report({"ERROR"}, SAID["text"])
            maker_window.redraw()
            return {"CANCELLED"}
        maker_window.redraw()
        return {"FINISHED"}


class _OnTrack(_Do):
    @classmethod
    def poll(cls, context):
        return context.scene is not None and track(context.scene) is not None


class FRESING_OT_rail_equip(_OnTrack, bpy.types.Operator):
    """Apply the country and train choices. Keeps hand-placed things and explicit wire choices"""

    bl_idname = "fresing.rail_equip"
    bl_label = "Set line equipment"

    all_lines: BoolProperty(name="All lines", description="Change all lines, including other kinds for the country only")

    def work(self, scene):
        from . import rail_beside, rail_side
        t = track(scene)
        style = FORM["style"]
        fleet = FORM[t.use] if t.use in ("metro", "tram") else "keep"
        net = RC.changed(W.kept(scene), t.id, self.all_lines, "" if style == "auto" else style, fleet)
        rails.put(scene, net)
        if rail_beside.choices(scene) is None:
            rail_beside.put(scene)
        if rail_side.choices(scene) is None:
            rail_side.put(scene)
        return "Line equipment set"


class FRESING_OT_rail_fitting(_OnTrack, bpy.types.Operator):
    """Add a fitting at the selected point, or halfway along the track when an end is selected. Press again to remove it"""

    bl_idname = "fresing.rail_fitting"
    bl_label = "Trackside equipment"

    kind: EnumProperty(name="Equipment", description="What stands by the selected track",
                       items=[("platform", "Platform", "A platform up to 60 m long on the left"),
                              ("wall_local", "Local noise wall", "A noise wall up to 60 m long on the right"),
                              ("house", "Relay house", "The local type of equipment house"),
                              ("crossbuck", "Crossing sign", "A pair of warning crosses on either side of a road"),
                              ("supply", "Automatic power", "Reset the power supply of this track to the usual one")])

    def work(self, scene):
        from . import rail_beside, rail_side
        from ..core import rail_side as S

        t = track(scene)
        if self.kind == "supply":
            rail_beside.set_kind(scene, t.id, "")
            return "Track power follows the usual choice"
        length = W.worked(scene).tracks[t.id].length
        m = point_metre(scene) if t.closed or 0 < point_of(scene) < len(t.points)-1 else length / 2
        side = rail_side.choices(scene) or S.Side()
        if self.kind in ("platform", "wall_local"):
            a, b = max(0., m-30.), min(length, m+30.)
            if b-a < 10:
                raise RailError("Choose a longer track for this")
            existing = next((v for v in side.longs if v.on == t.id and v.kind == self.kind and abs(v.a-a) < .02 and abs(v.b-b) < .02), None)
            if existing:
                rail_side.remove_along(scene, existing.id)
                return "Removed"
            rail_side.add_along(scene, self.kind, t.id, a, b, 1 if self.kind == "platform" else -1)
            result = rail_beside.beside(scene)
        else:
            if self.kind == "crossbuck" and not 4.5 < m < length - 4.5:
                raise RailError("Choose a point with room for signs on both sides")
            rows = tuple(("crossbuck", t.id, round(m + k*4.5, 2), k, 1) for k in (-1, 1)) if self.kind == "crossbuck" else (
                ("house", t.id, round(m, 2), -1, 1),)
            remove = all(q in side.own for q in rows)
            own = tuple(q for q in side.own if q not in rows) if remove else side.own + rows
            result = rail_side.change(scene, own=own)
            if remove:
                return "Removed"
        return result.problems[0].words if result and result.problems else "Trackside equipment added"


class FRESING_OT_rail_pick(_Do, bpy.types.Operator):
    """Picks this track, turnout, crossing or bridge: its settings show under the list and its points show in the view. A click on it in the view
    does the same"""

    bl_idname = "fresing.rail_pick"
    bl_label = "Pick a track"

    rid: StringProperty(name="Track", default="", options={"SKIP_SAVE", "HIDDEN"}, description="The track to pick")

    def work(self, scene):
        pick(scene, self.rid)


class FRESING_OT_rail_remove(_Do, bpy.types.Operator):
    """Takes the picked track, turnout, crossing, bridge or tunnel away; the ground comes back as it was under it. Tracks that branched off it stay where they
    are. Ctrl+Z brings it back"""

    bl_idname = "fresing.rail_remove"
    bl_label = "Remove"

    @classmethod
    def poll(cls, context):
        return context.scene is not None and bool(picked(context.scene))

    def work(self, scene):
        i = picked(scene)
        was = name(rails.net(scene), i)
        p = node(scene)
        if p is not None and p.other:
            raise RailError("Two tracks cross here: move or remove one of them")
        W.remove(scene, i)
        scene.fresing.maker.rail_pick = ""
        return f"{was} was removed"


class FRESING_OT_rail_split(_OnTrack, bpy.types.Operator):
    """Cuts the picked track in two at this point, or at the nearest straight: two tracks on the same line, each with a kind of its own"""

    bl_idname = "fresing.rail_split"
    bl_label = "Cut in two here"

    def work(self, scene):
        t = track(scene)
        n = len(t.points)
        m = point_metre(scene)
        laid = W.worked(scene).tracks[t.id]
        if not t.closed and (point_of(scene) in (0, n - 1) or not t.points):       # an end: its middle
            m = 0.5 * laid.length
        new = W.split(scene, t.id, m)
        return f"{t.name} was cut open" if not new else f"{t.name} was cut: {name(rails.net(scene), new)} goes on from it"


class FRESING_OT_rail_loose(_OnTrack, bpy.types.Operator):
    """Lets the picked track go from the ones it lies beside or branches off: it stays where it is and gets points of its own to drag"""

    bl_idname = "fresing.rail_loose"
    bl_label = "Cut loose"

    @classmethod
    def poll(cls, context):
        t = track(context.scene) if context.scene is not None else None
        return t is not None and bool(t.beside or t.start or t.end)

    def work(self, scene):
        t = track(scene)
        W.loose(scene, t.id)
        return f"{t.name} lies by itself now"


class FRESING_OT_rail_point_remove(_OnTrack, bpy.types.Operator):
    """Deletes this point of the track: the bend there goes. X with the mouse over a point in the view does the same"""

    bl_idname = "fresing.rail_point_remove"
    bl_label = "Delete the point"

    def work(self, scene):
        t, i = track(scene), point_of(scene)
        hs = [h for h in D.handles(W.worked(scene), t.id) if h.what == "point"]
        if not hs:
            raise RailError(f"{t.name} has no points of its own")
        W.delete_point(scene, t.id, hs[i])
        return f"Point {i + 1} of {t.name} was deleted"


class FRESING_OT_rail_show(_Do, bpy.types.Operator):
    """Turns the view to the place of this problem and picks the track"""

    bl_idname = "fresing.rail_show"
    bl_label = "Show the place"

    number: IntProperty(name="Problem", default=0, options={"SKIP_SAVE", "HIDDEN"}, description="Which problem of the list")

    def work(self, scene):
        ps = problems(scene)
        if not 0 <= self.number < len(ps):
            return ""
        p = ps[self.number]
        if any(t.id == p.track for t in rails.net(scene).tracks):
            pick(scene, p.track)
        area = maker_window.area_of(maker_window.window())
        w = W.worked(scene)
        if area is not None and p.track in w.tracks:
            q = w.tracks[p.track].line.at(min(max(p.m, 0.0), w.tracks[p.track].length))[0]
            rv = area.spaces.active.region_3d
            rv.view_location = (float(q[0]), float(q[1]), float(w.tracks[p.track].height(p.m)[0]))
            rv.view_distance = min(rv.view_distance, 80.0)
        return p.words


# --------------------------------------------------------------------------------------------------------------------
# the click tools

def no_light() -> None:
    LIGHT.update(lines=[], dots=[], bad=False)


def tool():
    """The running track tool, or None."""
    op = OW._TOOL.get("op") if OW.running() else None
    return op if isinstance(op, _RailTool) else None


def rail_lines(laid, up: float = LIFT, step: float = 2.0) -> list:
    """The two rails of a laid track as points in the world."""
    s = np.linspace(0.0, laid.length, max(2, int(laid.length / step) + 1))
    z = laid.height(s)[0] + up
    return [np.column_stack([laid.line.side(s, o), z]).tolist() for o in (0.5 * laid.gauge, -0.5 * laid.gauge)]


class _RailTool(OW._WaterTool):
    """A click tool that works with and without a terrain, on the ground and on a floor."""

    def begin(self, context, words: str) -> set:
        win = maker_window.window_of(context) or maker_window.window()
        area = maker_window.area_of(win)
        if area is None or bpy.app.background:
            self.report({"INFO"}, "Open the Surroundings maker first (Fresing > Surroundings maker…)")
            return {"CANCELLED"}
        if OW.running():
            OW.end_tool()
        from . import ops_maker_terrain
        ops_maker_terrain.end_tool()                     # one tool in the view at a time
        self._area, self._end_asked, self._made = area, False, 0
        OW._TOOL.update(op=self, line=[], dots=[], closed=False, kind="RAILS")
        OW._add_handler()
        no_light()
        say("")
        maker_window.say(words)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def finish(self, how: str = "CANCELLED") -> set:
        no_light()
        return super().finish(how)

    def ray(self, event):
        from . import maker_site_view as SV
        spot = SV._spot(event, self._area)
        return SV._ray(spot) if spot is not None else None

    def reach(self, p) -> float:
        """How near a track counts as on it: a few pixels, never less than its own width."""
        from . import maker_site_view as SV
        return min(max(CLOSE_PX * SV.metres_per_px(self._area, p), 1.5), 25.0)

    def bad(self, exc, more: str = "") -> None:
        say(str(exc), bad=True)
        maker_window.say(f"{SAID['text']}{more} · Esc stops", bad=True)
        maker_window.redraw()

    def modal(self, context, event):
        scene = context.scene
        done = "FINISHED" if self._made else "CANCELLED"
        if self.gone() or self._end_asked:
            self.leave(scene)
            return self.finish("FINISHED" if self._made else "CANCELLED")
        if event.type in OW.NAVIGATE or event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        press = event.value == "PRESS"
        if OW._undo_key(event):
            if self.half():
                maker_window.say("Backspace takes the last click back; Esc drops it")
                return {"RUNNING_MODAL"}
            say("")
            return {"PASS_THROUGH"}
        if event.type in {"ESC", "RIGHTMOUSE"} and press:
            if not self.half():
                return self.finish(done)
            self.drop(scene)
            return {"RUNNING_MODAL"}
        if event.type == "BACK_SPACE" and press:
            self.back(scene)
            return {"RUNNING_MODAL"}
        if event.type in {"RET", "NUMPAD_ENTER"} and press:
            self.enter(scene)
            return {"RUNNING_MODAL"}
        if event.type not in OW.MOVES and event.type != "LEFTMOUSE":
            return {"RUNNING_MODAL"}
        ray = self.ray(event)
        if ray is None:                                  # the page, another area: the user's own clicks
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" else {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE":
            if press:
                self.click(context, ray)
        else:
            self.over(context, ray)
        maker_window.redraw()
        return {"RUNNING_MODAL"}


def on_height(ray, z: float):
    from . import maker_site_view as SV
    q = SV._on_plane(ray, z)
    return (float(q[0]), float(q[1]), float(z)) if q is not None else None


class FRESING_OT_rail_draw(_RailTool, bpy.types.Operator):
    """Draws a railway track in the window's view: click along it, Enter ends it. Begin or end on another track and a turnout that fits is
    put in; across one a crossing is made. The ground is cut and filled for it. It also lies on a hall's floor, a quay or your own model"""

    bl_idname = "fresing.rail_draw"
    bl_label = "Draw a track"
    bl_options = set()                   # no UNDO: every finished track pushes its own step (task 0565)

    def invoke(self, context, event):
        self._clear()
        return self.begin(context, WORDS)

    def _clear(self) -> None:
        self._pts, self._hits, self._ids, self._floor, self._snap, self._base = [], [], (), None, None, None

    # ---- where the mouse is

    def at(self, context, ray):
        """((x, y, z), Hit or None, on a floor) under the mouse."""
        scene = context.scene
        if self._floor is not None and self._pts:
            p, floor = on_height(ray, self._floor), True
        else:
            got = W.surface(scene, context.evaluated_depsgraph_get(), ray)
            if got is None:
                return None
            p, floor = got
            if floor and self._pts:                      # begun on the ground: it stays there
                t = OW.terrain(scene)
                g = t.ray(tuple(ray[0]), tuple(ray[1])) if t is not None else on_height(ray, 0.0)
                p, floor = (tuple(float(v) for v in g[:3]) if g is not None else p), False
        if p is None:
            return None
        base = self._base if self._base is not None else W.worked(scene)
        return p, D.hit(base, p[0], p[1], self.reach(p)), floor

    def ring(self, p) -> bool:
        return len(self._pts) >= 3 and self._hits[0] is None and self.pixels(self._pts[0], p) <= CLOSE_PX

    # ---- the clicks

    def _lay(self, scene, pts, hits, closed: bool = False) -> bool:
        """The track through these clicks in the scene, worked out from the net before it."""
        try:
            self._ids = W.draw(scene, pts, want(scene, self._floor is not None), hits[0], hits[-1], closed, self._base)
        except ERRORS as exc:
            self.bad(exc, " · Backspace: back")
            return False
        say("")
        return True

    def click(self, context, ray) -> None:
        scene = context.scene
        got = self.at(context, ray)
        if got is None:
            maker_window.say("Nothing lies there to put a track on · " + WORDS, bad=True)
            return
        p, h, floor = got
        if not self._pts:
            self._snap, self._base = W.snapshot(scene), W.worked(scene)
            on_floor = h is not None and self._base.net.track(h.track).floor
            self._floor = p[2] if floor or on_floor else None
            if on_floor and not floor:
                self._floor = p[2]
            self._pts, self._hits = [p], [h]
            net = self._base.net
            maker_window.say((f"Goes on from {name(net, h.track)} · " if h and h.end else f"A turnout on {name(net, h.track)} · " if h else
                              "On this floor · " if self._floor is not None else "") + WORDS)
            return
        if math.dist(self._pts[-1][:2], p[:2]) < D.SAME:
            return
        if self.ring(p):
            if self._lay(scene, self._pts, [None], True):
                self.done(scene)
            return
        if self._lay(scene, [*self._pts, p], [*self._hits, h]):
            self._pts.append(p)
            self._hits.append(h)
            if h is not None:
                self.done(scene)                         # it ends where it joins
            else:
                maker_window.say(self.words(scene))

    def words(self, scene) -> str:
        w = W.worked(scene)
        laid = w.tracks[self._ids[0]]
        return f"{plural(len(self._pts), 'point')}, {_show(laid.length)} · {WORDS}"

    def half(self) -> bool:
        return bool(self._pts)

    def enter(self, scene) -> None:
        if self._ids:
            self.done(scene)
        else:
            maker_window.say("A track needs 2 points · " + WORDS, bad=bool(self._pts))

    def done(self, scene) -> None:
        """The track is finished: picked, one undo step, the tool ready for the next one."""
        ids = self._ids
        self._clear()
        no_light()
        net = rails.net(scene)
        if not ids or net is None or not any(t.id == ids[0] for t in net.tracks):
            return
        self._made += 1
        pick(scene, ids[0], 0)
        OW._push("Draw a track")
        told(scene, ids)
        maker_window.say(f"{name(net, ids[0])} was made · click to draw another · Esc stops")
        maker_window.redraw()

    def leave(self, scene) -> None:
        """Another tool, the window closed: a track that lies there is kept."""
        if self._ids:
            self.done(scene)

    def back(self, scene) -> None:
        if not self._pts:
            return
        self._pts.pop()
        self._hits.pop()
        if len(self._pts) >= 2:
            self._lay(scene, self._pts, self._hits)
        elif self._ids:
            W.put_back(scene, self._snap)
            self._ids = ()
        if not self._pts:
            self._clear()
        no_light()
        maker_window.say(WORDS)
        maker_window.redraw()

    def drop(self, scene) -> None:
        if self._ids:
            W.put_back(scene, self._snap)
            OW._push("Track dropped")                    # (its objects came and went after the last step: task 0565)
        self._clear()
        no_light()
        maker_window.say("The track was dropped · " + WORDS)
        maker_window.redraw()

    # ---- the light form that follows the mouse

    def over(self, context, ray) -> None:
        got = self.at(context, ray)
        no_light()
        if got is None:
            return
        p, h, _floor = got
        LIGHT["dots"] = [(q[0], q[1], q[2] + LIFT) for q in self._pts]
        if not self._pts:
            if h is not None:
                net = W.kept(context.scene)
                maker_window.say((f"Goes on from the end of {name(net, h.track)}" if h.end else f"A turnout on {name(net, h.track)}") + " · " + WORDS)
            return
        if math.dist(self._pts[-1][:2], p[:2]) < D.SAME:
            return
        light(context.scene, self._base, [*self._pts, p], want(context.scene, self._floor is not None), self._hits[0], h, self.ring(p), p[2])


def told(scene, ids) -> None:
    """The message row after a track was made: what it is, and the first thing that does not fit."""
    w = W.worked(scene)
    words = [p.words for i in ids for p in problems(scene, i)]
    first = label(w, w.net.track(ids[0]))
    say(f"Made: {first}" + (f" and {plural(len(ids) - 1, 'track')} beside it" if len(ids) > 1 else "") + (f" – {words[0]}" if words else ""), bad=bool(words))


def light(scene, base, pts, wanted, start, end, ring: bool, z: float) -> None:
    """The track these clicks would make, as light lines, and its tightest bend on the help line. The base net stays as it is."""
    try:
        net, ids = D.lay(base, pts[:-1] if ring else pts, D.replace(wanted, floor=False, heights=()), start, None if ring else end, ring)
        w = N.work(D.only(net, ids))
    except RailError as exc:
        LIGHT["lines"] = [[(q[0], q[1], q[2] + LIFT) for q in pts]]
        LIGHT["bad"] = True
        maker_window.say(str(exc), bad=True)
        return
    ground = W.ground(scene) if not wanted.floor else (lambda x, y: np.full(np.shape(x), z))
    for i in ids:
        t = w.tracks[i]
        s = np.linspace(0.0, t.length, max(2, int(t.length / 4.0) + 1))
        for o in (0.5 * t.gauge, -0.5 * t.gauge):
            q = t.line.side(s, o)
            LIGHT["lines"].append(np.column_stack([q, ground(q[:, 0], q[:, 1]) + LIFT]).tolist())
    off = [p for p in w.problems if p.kind in ("bend", "room", "s_bend", "overlap", "turnout")]
    LIGHT["bad"] = bool(off)
    bends = [b.r for b in w.tracks[ids[0]].bends]
    maker_window.say(off[0].words.replace(f"'{w.name(off[0].track)}' at", "At") if off else
                     f"{_show(w.tracks[ids[0]].length)}" + (f" · tightest bend {_show(min(bends))} radius" if bends else " · straight")
                     + (" · a turnout there" if end is not None and not end.end and not ring else "") + " · click · Enter ends it", bad=bool(off))


class FRESING_OT_rail_yard(_RailTool, bpy.types.Operator):
    """Lays a whole yard: click the track it leaves, then move for its side and length and click again. The tracks, the turnouts between them and the
    buffer stops are put in"""

    bl_idname = "fresing.rail_yard"
    bl_label = "Yard…"
    bl_options = set()                   # no UNDO: the second click pushes its own step (task 0565)

    @classmethod
    def poll(cls, context):
        if context.scene is None or rails.net(context.scene) is None:
            cls.poll_message_set(WAITING)
            return False
        return True

    def invoke(self, context, event):
        self._hit, self._last = None, ("right", 1)
        return self.begin(context, YARD[0])

    def half(self) -> bool:
        return self._hit is not None

    def asked(self, scene, p) -> tuple:
        """(reach, side, way) the mouse at ``p`` asks for."""
        ln = self._base.tracks[self._hit.track].line
        m, o, past = (float(v) for v in ln.locate(p[0], p[1]))
        q, d, _k = ln.at(self._hit.m)
        v = np.array(p[:2]) - q
        way = 1 if float(v @ d) >= 0 else -1
        return max(abs(m - self._hit.m), abs(float(v @ d))), ("left" if o * way > 0 else "right"), way

    def click(self, context, ray) -> None:
        scene = context.scene
        got = W.surface(scene, context.evaluated_depsgraph_get(), ray)
        if got is None:
            return
        p = got[0]
        if self._hit is None:
            h = D.hit(W.worked(scene), p[0], p[1], self.reach(p))
            if h is None:
                maker_window.say("Click on a track: the yard branches off it · Esc stops", bad=True)
                return
            self._hit, self._base = h, W.worked(scene)
            maker_window.say(YARD[1])
            return
        self.make(scene, *self.asked(scene, p))

    def enter(self, scene) -> None:
        if self._hit is not None:
            self.make(scene, YARD_LONG, *self._last)

    def make(self, scene, reach, side, way) -> None:
        maker_window.say("Laying the yard …")
        try:
            ids = W.yard(scene, self._hit.track, self._hit.m, FORM["tracks"], reach, side, way, FORM["both"], want(scene), self._base)
        except ERRORS as exc:
            self.bad(exc, " · click another place")
            return
        self._hit = None
        no_light()
        self._made += 1
        pick(scene, ids[0], 0)
        OW._push("Lay a yard")
        words = [q.words for i in ids for q in problems(scene, i)]
        say(f"Made: a yard of {plural(len(ids), 'track')}" + (f" – {words[0]}" if words else ""), bad=bool(words))
        maker_window.say(f"The yard was made · {YARD[0]}")

    def over(self, context, ray) -> None:
        scene = context.scene
        no_light()
        got = W.surface(scene, context.evaluated_depsgraph_get(), ray) if self._hit is not None else None
        if got is None:
            return
        reach, side, way = self.asked(scene, got[0])
        self._last = (side, way)
        try:
            net, ids = D.yard_to(self._base, self._hit.track, self._hit.m, FORM["tracks"], reach, side, way, FORM["both"], want(scene))
            w = N.work(D.only(net, ids))
        except RailError as exc:
            maker_window.say(str(exc), bad=True)
            return
        z = got[0][2] + LIFT
        for i in ids:
            s = np.linspace(0.0, w.tracks[i].length, max(2, int(w.tracks[i].length / 4.0) + 1))
            q = w.tracks[i].line.at(s)[0]
            LIGHT["lines"].append(np.column_stack([q, np.full(len(q), z)]).tolist())
        maker_window.say(f"{plural(len(ids), 'track')}, the shortest {_show(min(w.tracks[i].length for i in ids))} · {YARD[1]}")

    def back(self, scene) -> None:
        self.drop(scene)

    def drop(self, scene) -> None:
        self._hit = None
        no_light()
        maker_window.say(YARD[0])
        maker_window.redraw()

    def leave(self, scene) -> None:
        self._hit = None


# --------------------------------------------------------------------------------------------------------------------
# the Map view

_MAP: dict = {}


def draw_map(scene) -> None:
    """The tracks over the Map's picture (called by ``maker_map.draw_view``): a white line with dark edges, the picked one blue."""
    w = rails.worked(scene)
    if w is None:
        return
    if _MAP.get("w") is not w:
        _MAP.clear()
        _MAP.update(w=w, lines={i: [(float(x), float(y), 0.0) for x, y in t.line.at(np.linspace(0.0, t.length, max(2, int(t.length / 3.0) + 1)))[0]]
                                for i, t in w.tracks.items() if "/" not in i})
    from . import maker_site_view as SV
    on = scene.fresing.maker.rail_pick
    for i, pts in _MAP["lines"].items():
        SV._lines(pts, (0.35, 0.75, 1.0, 1.0) if i == on else (0.95, 0.95, 0.95, 1.0), 2.0, "LINE_STRIP")


CLASSES = (FRESING_OT_rail_fitting, FRESING_OT_rail_pick, FRESING_OT_rail_equip, FRESING_OT_rail_remove, FRESING_OT_rail_split, FRESING_OT_rail_loose, FRESING_OT_rail_point_remove,
           FRESING_OT_rail_show, FRESING_OT_rail_draw, FRESING_OT_rail_yard)
