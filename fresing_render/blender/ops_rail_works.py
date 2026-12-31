"""The Outdoor tab's **Railway tracks** step: bridges, tunnels, walls … put on a track (task 0904g): their click tool and the page's fields. What a change does is
``maker_rail_works.py``; the page is ``ui_rail_works.py``; dragging their ends in the view is ``maker_rails_view.py``.

One kind is chosen by its picture, then **Put it on a track**: a click on a track makes it, as long as the ground there asks for. One undo step per click."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty

from ..core import rail_draw as D
from ..core import rail_net as N
from ..core import rail_work_fits as FT
from ..core import rail_work_kinds as WK
from ..core.rail_line import RailError
from . import maker_rail_works as K
from . import maker_rails as W
from . import maker_window
from . import ops_maker_rails as OR
from . import ops_maker_water as OW
from . import rails, units_fields

FORM = {"kind": FT.FITS}      # what the next one is: not saved
WAITING = "Draw a track first: it goes on that one"
PUT = "Click on a track where the {name} goes · Esc stops"
KIND_IDS = list(WK.KINDS)
NEW_IDS = [FT.FITS, *KIND_IDS]
FIT_NAME, FIT_WORDS = "The one that fits", ("The app looks at what the track crosses there – a street, a brook, wide water, a valley, a hill – and takes a bridge or a tunnel that "
                                             "is really built like that.")
STUFF_ITEMS = [("few", "Few", "Bare: hardly anything beside it"), ("usual", "Usual", "What usually stands there: stairs, a fence, drains, signs, bushes, stones, reeds"),
               ("many", "Many", "Full: a noise wall or a net, more signs, fences, green and stones")]
CARE_ITEMS = [(i or "track", n, "How old and dirty its walls and its steel look", c) for c, (i, n) in enumerate(WK.CARE.items())]
SIDE_ITEMS = [(i, n, "On this side of the track, looking the way it was drawn" if i != "both" else "On both sides of the track") for i, n in WK.SIDES.items()]
DECK_ITEMS = [("timber", WK.DECKS["timber"], "The rails lie on heavy timbers over the steel; you look through between them"),
              ("ballast", WK.DECKS["ballast"], "The stones and sleepers go on over the bridge in a steel trough")]
_ITEMS: dict = {}                # Blender does not keep an enum's words: they live here


def work(scene):
    """The picked bridge, tunnel … (``rail_net.Work``), or None."""
    return K.get(scene, scene.fresing.maker.rail_pick)


def short(kind: str) -> str:
    if kind == FT.FITS:
        return "bridge or tunnel that fits"
    n = WK.KINDS[kind].name
    return n[0].lower() + n[1:]


def label(net, k) -> str:
    """One row of the list: "Bridge 1 · Concrete bridge · 32 m · Track 1"."""
    words = WK.KINDS[k.kind].name
    return f"{k.name or k.id}" + (f" · {words}" if not (k.name or "").startswith(words) else "") + f" · {OR._show(k.b - k.a)} · {OR.name(net, k.on)}"


def kind_items(group: str = "") -> list:
    from . import ui_rail_works
    key = ("kinds", group)
    if key not in _ITEMS:
        _ITEMS[key] = [(k.id, k.name, k.words, ui_rail_works.picture(k.id), KIND_IDS.index(k.id)) for k in WK.KINDS.values() if group in ("", k.group)]
    return _ITEMS[key]


def new_items() -> list:
    from . import ui_rail_works
    if "new" not in _ITEMS:
        _ITEMS["new"] = [(FT.FITS, FIT_NAME, FIT_WORDS, ui_rail_works.picture(FT.FITS), 0), *((i, n, d, c, j + 1) for i, n, d, c, j in kind_items())]
    return _ITEMS["new"]


def _mouth_items(second: bool) -> list:
    if ("mouth", second) not in _ITEMS:
        first = ("same", "As the first end", "Both ends look the same") if second else ("walls", "What goes with its walls", "Stone, brick or plain concrete, as its look")
        from . import ui_rail_works
        rows = [(i, k.name, k.words, ui_rail_works.picture("mouth_" + i), c + 1) for c, (i, k) in enumerate(WK.MOUTHS.items())]
        _ITEMS["mouth", second] = [(*first, 0, 0), *rows]
    return _ITEMS["mouth", second]


def _look_items(self, _context):
    k = work(self.id_data)
    kind = k.kind if k is not None else "concrete"
    if ("looks", kind) not in _ITEMS:
        _ITEMS["looks", kind] = [(i, n, "What it is made of or painted in", c) for c, (i, n) in enumerate(WK.KINDS[kind].looks)]
    return _ITEMS["looks", kind]


def _get(scene, what: str, default):
    k = work(scene)
    if k is None:
        return default
    if what == "kind":
        return KIND_IDS.index(k.kind)
    if what in ("from", "to"):
        return float(k.a if what == "from" else k.b)
    if what == "span":
        return float(WK.span(k.kind, k.span))
    if what == "look":
        return [i for i, _n in WK.KINDS[k.kind].looks].index(WK.look(k.kind, k.look))
    if what == "deck":
        return list(WK.DECKS).index(WK.deck(k.kind, k.deck) or "timber")
    if what in ("mouth", "mouth2"):
        v = getattr(k, what)
        return list(WK.MOUTHS).index(v) + 1 if v in WK.MOUTHS else 0
    if what == "stuff":
        return list(WK.STUFF).index(k.stuff or "usual")
    if what == "care":
        return list(WK.CARE).index(k.care)
    if what == "paint":
        return not k.clean
    return list(WK.SIDES).index(k.side)


def _set(scene, what: str, value) -> None:
    """A field changed on the page: the change, or its refusal on the message row. Blender pushes the undo step."""
    k = work(scene)
    if k is None or _get(scene, what, value) == value:
        return
    row = WK.KINDS[k.kind]
    try:
        if what == "kind":
            K.change(scene, k.id, kind=KIND_IDS[int(value)], look="", deck="", span=0.0)
        elif what in ("from", "to"):
            K.change(scene, k.id, **{"a" if what == "from" else "b": round(float(value), 3)})
        elif what == "span":
            v = round(float(value), 3)
            if v and not row.span_range[0] <= v <= row.span_range[1]:
                raise RailError(f"{row.span_words}: {OR._show(row.span_range[0])} to {OR._show(row.span_range[1])}")
            K.change(scene, k.id, span=v)
        elif what == "look":
            K.change(scene, k.id, look=row.looks[int(value)][0])
        elif what == "deck":
            K.change(scene, k.id, deck=list(WK.DECKS)[int(value)])
        elif what in ("mouth", "mouth2"):
            K.change(scene, k.id, **{what: ["", *WK.MOUTHS][int(value)]})
        elif what == "stuff":
            K.change(scene, k.id, stuff=list(WK.STUFF)[int(value)])
        elif what == "care":
            K.change(scene, k.id, care=list(WK.CARE)[int(value)])
        elif what == "paint":
            K.change(scene, k.id, clean=not value)
        else:
            K.change(scene, k.id, side=list(WK.SIDES)[int(value)])
        OR.say("")
    except OR.ERRORS as exc:
        OR.say(str(exc), bad=True)
    maker_window.redraw()


def _of(what: str, default):
    return {"get": lambda self: _get(self.id_data, what, default), "set": lambda self, v: _set(self.id_data, what, v)}


def _new_get(_self) -> int:
    return NEW_IDS.index(FORM["kind"])


def _new_set(_self, v) -> None:
    FORM["kind"] = NEW_IDS[int(v)]


def _own_kinds(self, _context):
    k = work(self.id_data)
    return kind_items(WK.KINDS[k.kind].group if k is not None and WK.KINDS[k.kind].group == "bridge" else "")


MAKER_PROPS = {
    "rail_work_new": EnumProperty(name="What goes on the track", items=lambda self, context: new_items(), get=_new_get, set=_new_set,
                                  description="Click the picture to see everything a track can lie on, in or between. The first one leaves the choice to the app"),
    "rail_work_kind": EnumProperty(name="Kind", items=_own_kinds, **_of("kind", 0), description="Another kind of bridge in the same place"),
    "rail_work_from": units_fields.shown_in(FloatProperty(
        name="From", min=0.0, max=100000.0, subtype="DISTANCE", unit="LENGTH", precision=1, **_of("from", 0.0),
        description="Where it begins, measured along the track. Drag its end in the view for the same"), "distance"),
    "rail_work_to": units_fields.shown_in(FloatProperty(
        name="To", min=0.0, max=200000.0, subtype="DISTANCE", unit="LENGTH", precision=1, **_of("to", 0.0),
        description="Where it ends, measured along the track. Drag its end in the view for the same"), "distance"),
    "rail_work_span": units_fields.shown_in(FloatProperty(
        name="Distance", min=0.0, max=1000.0, subtype="DISTANCE", unit="LENGTH", precision=1, **_of("span", 0.0),
        description="How far apart its piers, stairs, stands or rails are. Piers keep off a road or a track under the bridge. 0 takes the usual distance"), "distance"),
    "rail_work_look": EnumProperty(name="Look", items=_look_items, **_of("look", 0), description="What it is made of or painted in"),
    "rail_work_deck": EnumProperty(name="Track on it", items=DECK_ITEMS, **_of("deck", 0), description="What the rails lie on where they go over this bridge"),
    "rail_work_mouth": EnumProperty(name="First end", items=lambda self, context: _mouth_items(False), **_of("mouth", 0),
                                    description="How the tunnel begins at its first end: a wall of stone or concrete, bare rock, a hood, a gallery, a ramp"),
    "rail_work_mouth2": EnumProperty(name="Other end", items=lambda self, context: _mouth_items(True), **_of("mouth2", 0),
                                     description="How the tunnel begins at its other end"),
    "rail_work_stuff": EnumProperty(name="Beside it", items=STUFF_ITEMS, **_of("stuff", 1),
                                    description="How much stands on and beside it by itself. Nothing comes in the way of a train, a road or water"),
    "rail_work_care": EnumProperty(name="Care", items=CARE_ITEMS, **_of("care", 0),
                                   description="Freshly painted and clean, used, or old with rust, soot, moss and patches"),
    "rail_work_paint": BoolProperty(name="Paint on the walls", **_of("paint", True),
                                    description="Now and then somebody painted shapes on a wall. Off: never on this one"),
    "rail_work_side": EnumProperty(name="Side", items=SIDE_ITEMS, **_of("side", 0), description="On which side of the track it stands"),
}


class FRESING_OT_rail_work_put(OR._RailTool, bpy.types.Operator):
    """Puts the thing in the picture on a track: click on the track where it goes. A bridge reaches over the road, water or dip there and lifts the track where it is
    too low; a tunnel goes through the hill"""

    bl_idname = "fresing.rail_work_put"
    bl_label = "Put it on a track"
    bl_options = set()                   # no UNDO: every click pushes its own step (task 0565)

    @classmethod
    def poll(cls, context):
        if context.scene is None or rails.net(context.scene) is None:
            cls.poll_message_set(WAITING)
            return False
        return True

    def invoke(self, context, event):
        return self.begin(context, self.words())

    def words(self) -> str:
        return PUT.format(name=short(FORM["kind"]))

    def half(self) -> bool:
        return False

    def on(self, context, ray):
        got = W.surface(context.scene, context.evaluated_depsgraph_get(), ray)
        if got is None:
            return None
        w = W.worked(context.scene)
        h = D.hit(w, got[0][0], got[0][1], self.reach(got[0]))
        if h is None:                                    # (a track high over the ground: where the ray passes it)
            z = [float(t.height(0.5 * t.length)[0]) for t in w.tracks.values()]
            for level in sorted(set(round(v, 1) for v in z), reverse=True)[:8]:
                p = OR.on_height(ray, level)
                h = D.hit(w, p[0], p[1], self.reach(p)) if p is not None else None
                if h is not None and abs(float(w.tracks[h.track].height(h.m)[0]) - level) < 1.0:
                    break
                h = None
        return h

    def click(self, context, ray) -> None:
        scene = context.scene
        h = self.on(context, ray)
        if h is None:
            maker_window.say("There is no track there · " + self.words(), bad=True)
            return
        try:
            wid, said = K.add(scene, FORM["kind"], h.track, h.m)
        except OR.ERRORS as exc:
            self.bad(exc)
            return
        self._made += 1
        OR.pick(scene, wid, 0)
        OW._push(f"Add a {short(K.get(scene, wid).kind)}")
        told(scene, wid, said)
        maker_window.say(f"{OR.SAID['text']} · click to put another · Esc stops", bad=OR.SAID["bad"])

    def over(self, context, ray) -> None:
        h = self.on(context, ray)
        OR.no_light()
        if h is None:
            maker_window.say(self.words())
            return
        t = W.worked(context.scene).tracks[h.track]
        p = t.line.at(h.m)[0]
        OR.LIGHT["dots"] = [(float(p[0]), float(p[1]), float(t.height(h.m)[0]) + OR.LIFT)]
        maker_window.say(f"Click: {'the' if FORM['kind'] == FT.FITS else 'a'} {short(FORM['kind'])} here on {OR.name(rails.net(context.scene), h.track)} · Esc stops")

    def enter(self, scene) -> None:
        maker_window.say(self.words())

    def back(self, scene) -> None:
        maker_window.say("Ctrl+Z takes the last one away · " + self.words())

    def drop(self, scene) -> None:
        OR.no_light()

    def leave(self, scene) -> None:
        OR.no_light()


def told(scene, wid: str, said: str = "") -> None:
    """The message row after one was made: what it is, what else was done, and what does not fit."""
    net = rails.net(scene)
    words = [p.words for p in K.problems(scene, wid)]
    OR.say(f"Made: {label(net, K.get(scene, wid))}" + (f" – {said}" if said else "") + (f" – {words[0].partition(': ')[2]}" if words else ""), bad=bool(words))


class Hold:
    """One end of the picked bridge, tunnel … taken hold of in the view (``maker_rails_view``'s grab operator drives it as its own hold of a point)."""

    def __init__(self, scene, wid: str, end: int, p):
        self.scene, self.wid, self.end, self.z = scene, wid, end, float(p[2])
        self.base = rails.worked(scene)
        self.work = self.new = K.get(scene, wid)
        self.tid = self.work.on
        self.moved, self.pressed, self.off = False, None, (0.0, 0.0)

    def ground(self, ray):
        from . import maker_site_view as SV
        return SV._on_plane(ray, self.z)

    def to(self, g, _reach: float) -> None:
        self.moved = True
        self.new = K.to_mouse(self.scene, self.base, self.work, self.end, g[0] + self.off[0], g[1] + self.off[1])
        from ..core import rail_works as RW
        from . import rail_works as RWB
        s = RW.Site(self.base, self.new, RWB.step(self.scene))
        P, _d, n = s.at(s.u)
        OR.LIGHT.update(lines=[[(float(p[0] + v[0] * y), float(p[1] + v[1] * y), float(p[2]) + OR.LIFT) for p, v, y in zip(P, n, e)]
                               for e in (s.left + 1.6, s.right - 1.6)], dots=[tuple(float(v) for v in P[-1 if self.end else 0])], bad=False)

    def due(self, _now) -> bool:
        return False                                     # (the ground and the shape are made at the release)

    def words(self) -> None:
        from . import maker_rails_view as V
        V._say(f"{OR._show(self.new.b - self.new.a)} long · let go to keep it · Esc puts it back")

    def back(self) -> None:
        pass

    def drop(self) -> bool:
        try:
            K.change(self.scene, self.wid, a=self.new.a, b=self.new.b)
        except OR.ERRORS as exc:
            OR.say(str(exc), bad=True)
            return False
        OW._push("Move an end")
        ps = K.problems(self.scene, self.wid)
        OR.say(ps[0].words if ps else "", bad=bool(ps))
        return True


class FRESING_OT_rail_doors(OR._OnTrack, bpy.types.Operator):
    """Puts an open roller door, wide and high enough for a train, into every wall of the workshop the picked track runs through"""

    bl_idname = "fresing.rail_doors"
    bl_label = "Doors where it enters the hall"

    @classmethod
    def poll(cls, context):
        from . import maker_workshop
        if context.scene is None or OR.track(context.scene) is None:
            return False
        if not maker_workshop.has_workshop(context.scene):
            cls.poll_message_set("There is no workshop: make one on the Workshop tab first")
            return False
        return True

    def work(self, scene):
        from ..core.words import plural
        n = K.doors(scene, OR.track(scene).id)
        return f"{plural(n, 'door')} put in"


CLASSES = (FRESING_OT_rail_work_put, FRESING_OT_rail_doors)
