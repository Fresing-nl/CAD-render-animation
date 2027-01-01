"""The buttons of the Outdoor tab's **Generate a yard, quay or field…** and of its step **Surfaces, quays, fences** (task
0860h). The work is ``maker_area.py``, the pages are ``ui_maker_area.py``.

**The form** keeps nothing in the project: its fields (``MAKER_PROPS`` with a get and a set) read and write ``FORM``, a plain
dict, filled again from the area that stands whenever that changed (an undo, Again).

One click tool, ``fresing.area_draw``: SURFACE / FENCE / QUAY = a line corner by corner, MOVE = the picked piece from here to
there, GATE = a gate in the picked fence. One undo step per finished change, no ``UNDO`` flag (task 0565).
"""

from __future__ import annotations

import json
import math

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty

from ..core import area_gen as G
from ..core import area_pieces as A
from ..core import terrain as T
from ..core.words import plural
from . import maker_area as M
from . import maker_window
from . import ops_maker_water as OW
from .units_fields import shown_in

ERRORS = (T.TerrainError, ValueError)
OPEN = {"on": False}
FORM: dict = {}
SAID = {"text": "", "bad": False}                   # the Generate page's line
PSAID = {"text": "", "bad": False}                  # the step's line
BACK: list = []                                     # the records before, this session
BACK_MOST = 50
ANY = "ANY"
SIZE_WORDS = {"S": "Small", "M": "Medium", "L": "Large"}


def forget(*_args) -> None:
    FORM.clear()
    FORM.update({"kind": "yard", "size": "M", "text": None, "fixed": {}, "keep": True, "key": None})
    BACK.clear()
    SAID.update(text="", bad=False)
    PSAID.update(text="", bad=False)


forget()


def _fill(scene) -> None:
    """The form shows the area that stands as soon as it is another one."""
    r = M.record(scene)
    key = json.dumps([r[k] for k in ("kind", "size", "number", "fixed")], sort_keys=True) if r is not None else ""
    if FORM["key"] == key:
        return
    FORM["key"], FORM["text"] = key, None
    SAID.update(text="" if FORM.pop("mine", None) != key else SAID["text"])
    if r is not None:
        FORM.update(kind=r["kind"], size=r["size"], fixed=dict(r["fixed"]), keep=bool(r.get("own")) or FORM["keep"])


def number_now(scene) -> str:
    if FORM["text"] is not None:
        return FORM["text"]
    r = M.record(scene)
    return str(r["number"]) if r is not None else "1"


def _number(text) -> int:
    try:
        n = int(str(text).strip())
    except ValueError:
        n = 0
    if not G.NUMBERS[0] <= n <= G.NUMBERS[1]:
        raise G.AreaGenError(f"The number is a whole number from {G.NUMBERS[0]} to {G.NUMBERS[1]}.")
    return n


def fixed() -> dict:
    keys = {w.key for w in G.wishes(FORM["kind"])} | {"busy"}
    out = {k: v for k, v in FORM["fixed"].items() if k in keys}
    if "hall" in out and out["hall"] not in G.halls_for(FORM["kind"]):
        del out["hall"]
    return out


def held_words() -> str:
    n = len([k for k in fixed() if k != "busy"])
    return f"{plural(n, 'wish', 'wishes')} held" if n else "all as they come"


def keeps(scene) -> bool:
    return bool(FORM["keep"]) and bool(M.own_buildings(scene))


def would_lose(scene) -> tuple:
    title, text = M.would_lose(scene, keep_workshop=keeps(scene))
    return title, text


def _need_open(scene) -> None:
    from . import maker_workshop as MW
    if MW.locked(scene):
        raise G.AreaGenError("The Client view is locked: unlock it to change the surroundings.")


def _entry(scene):
    r = M.record(scene)
    return None if r is None else json.loads(json.dumps({k: r[k] for k in ("rules", "kind", "size", "number", "fixed", "own")}))


def _rules(record, number):
    """Pressing Generate again on a saved number keeps its layout, even at another traffic level."""
    if record and (FORM["kind"], FORM["size"], number) == (record["kind"], record["size"], record["number"]):
        def layout(wishes):
            return {k: v for k, v in wishes.items() if k != "busy"}
        if layout(record["fixed"]) == layout(fixed()):
            return record["rules"]
    return G.RULES


def generate(scene, number=None, remember: bool = True, rules: int | None = None) -> str:
    """**Generate**: the page's kind, size, number and wishes. Returns the page's line."""
    _need_open(scene)
    _fill(scene)
    n = _number(number_now(scene) if number is None else number)
    was = _entry(scene)
    if rules is None:
        rules = _rules(was, n)
    out = M.generate(scene, FORM["kind"], FORM["size"], n, fixed(), keeps(scene), rules)
    if was is not None and remember:
        BACK.append(was)
        del BACK[:-BACK_MOST]
    FORM["key"] = None
    _fill(scene)
    FORM["mine"] = FORM["key"]
    return M.words(scene, out)


def again(scene) -> str:
    """**Again**: the next number."""
    _fill(scene)
    r = M.record(scene)
    if r is None:
        raise G.AreaGenError("Press Generate first: there is no generated area to go on from.")
    return generate(scene, r["number"] % G.NUMBERS[1] + 1)


def vehicles_of(scene, which: str) -> list:
    """The vehicles that Generate, Again or Back would put there: their shapes are made before anything is changed."""
    from . import maker_area_use
    _fill(scene)
    try:
        if which == "back":
            r = back_to(scene) or {}
            ask = r["kind"], r["size"], r["number"], r["fixed"], r["own"] and bool(M.own_buildings(scene)), r["rules"]
        else:
            r = M.record(scene)
            n = r["number"] % G.NUMBERS[1] + 1 if which == "again" and r is not None else _number(number_now(scene))
            ask = FORM["kind"], FORM["size"], n, fixed(), keeps(scene), _rules(r, n)
        return [q[0] for q in maker_area_use.specs(M.planned(scene, *ask)[0].data)]
    except (*ERRORS, KeyError):                            # (the work itself says what is wrong)
        return []


def back_to(scene):
    r = _entry(scene)
    if r is None:
        return None
    while BACK and BACK[-1] == r:                          # (an undo went back there already)
        BACK.pop()
    if BACK:
        return BACK[-1]
    return {**r, "number": r["number"] - 1} if r["number"] > G.NUMBERS[0] else None


def back(scene) -> str:
    _fill(scene)
    r = back_to(scene)
    if r is None:
        raise G.AreaGenError("There is no area before this one.")
    FORM.update(kind=r["kind"], size=r["size"], fixed=dict(r["fixed"]), keep=r["own"])
    line = generate(scene, r["number"], remember=False, rules=r["rules"])
    if BACK:
        BACK.pop()
    return line


# =====================================================================================================================
# the picked piece
# =====================================================================================================================

KIND_WORDS = {"ground_pad": "Level ground", "surface": "Surface", "quay": "Quay", "fence": "Fence"}
KIND_ICONS = {"ground_pad": "PIVOT_BOUNDBOX", "surface": "MESH_PLANE", "quay": "MOD_OCEAN", "fence": "MOD_LATTICE"}


def rows(scene) -> list:
    """The pieces of the list: the surfaces, quays and fences, and the level ground that is no car park's own."""
    return [s for s in M.pieces(scene) if not s.id.startswith("car park")]


def name_of(scene, st) -> str:
    same = [s for s in rows(scene) if s.KIND == st.KIND]
    n = f" {same.index(st) + 1}" if len(same) > 1 else ""
    more = {"surface": lambda: st.surface, "quay": lambda: {"concrete": "concrete wall", "sheet": "sheet piles"}[st.wall],
            "fence": lambda: {"mesh": "mesh", "palisade": "steel pales"}[st.style] + (f", {plural(len(st.gates), 'gate')}" if st.gates else "")}.get(st.KIND)
    return KIND_WORDS[st.KIND] + n + (f" · {more()}" if more else "")


def picked(scene):
    pid = scene.fresing.maker.area_pick
    have = rows(scene)
    return next((s for s in have if s.id == pid), None)


def psay(text: str, bad: bool = False) -> None:
    PSAID.update(text=" ".join(str(text).split()), bad=bad)


def _middle_z(st) -> float:
    x, y = A._middle(st.outline)
    return st.plane[0] + st.plane[1] * x + st.plane[2] * y


def _value(st, key: str):
    if key == "z":
        return _middle_z(st)
    v = getattr(st, key)
    return v



def _get(key, default, items=None):
    def get(self):
        st = picked(self.id_data)
        v = _value(st, key) if st is not None and st.KIND in _FIELD_KINDS[key] else default
        return [i[0].lower() for i in items].index(str(v)) if items else v
    return get


def _set(key, items=None):
    def put(self, v):
        scene = self.id_data
        st = picked(scene)
        if st is None or st.KIND not in _FIELD_KINDS[key]:
            return
        v = items[int(v)][0].lower() if items else v
        if _value(st, key) == v:
            return
        change = {key: v}
        if key == "z":
            change = {"plane": (st.plane[0] + float(v) - _middle_z(st), st.plane[1], st.plane[2])}
        elif key == "edge" and v == "kerb" and st.surface == "gravel":
            psay("Gravel has no kerb: pick an edging", True)
            return
        try:
            M.change(scene, st.id, **change)
            psay("")
        except ERRORS as e:
            psay(str(e), True)
        maker_window.redraw()
    return put


def _f(prop, key, name, text, default, items=None, **kw):
    if items:
        return prop(name=name, description=text, items=[(*i, k) for k, i in enumerate(items)], get=_get(key, default, items), set=_set(key, items), **kw)
    return prop(name=name, description=text, get=_get(key, default), set=_set(key), **kw)


_FIELD_KINDS = {"surface": ("surface",), "drain": ("surface",), "edge": ("surface",), "fall": ("surface",), "z": ("surface", "ground_pad"),
                "bank": ("surface", "ground_pad", "quay"), "wall": ("quay",), "top": ("quay",), "level": ("quay",), "depth": ("quay",), "bollards": ("quay",),
                "fenders": ("quay",), "ladders": ("quay",), "kerb": ("quay",), "style": ("fence",), "height": ("fence",)}
_TOP = [("CONCRETE", "Concrete", "Concrete slabs with joints, worn by the work on them"), ("ASPHALT", "Asphalt", "Dark asphalt"),
        ("GRAVEL", "Gravel", "Gravel on the ground, its edge frayed out")]
_EDGE = [("NONE", "None", "No edging"), ("FLUSH", "Edging", "A concrete edging, level with the top"), ("KERB", "Kerb", "A kerb that stands up round it")]
_DRAIN = [("SIDE", "To one side", "The whole surface falls to one side"), ("CHANNEL", "To drains", "It falls to drain channels in the surface"),
          ("RIDGE", "Off a ridge", "It falls to both sides of a line in the middle")]
_WALL = [("CONCRETE", "Concrete", "A concrete wall"), ("SHEET", "Sheet piles", "Steel sheet piles with a concrete coping")]
_STYLE = [("MESH", "Mesh", "Welded wire mesh between steel posts"), ("PALISADE", "Steel pales", "Pointed steel pales on two rails")]
_LEN = {"unit": "LENGTH", "subtype": "DISTANCE", "precision": 2}


def _over(read, write) -> dict:
    """get / set of a field over ``FORM``."""
    def get(self):
        _fill(self.id_data)
        return read(self.id_data)

    def set_(self, v):
        _fill(self.id_data)
        write(self.id_data, v)
    return {"get": get, "set": set_}


def _wish_field(w):
    def hold(_sc, v):
        if v is None:
            FORM["fixed"].pop(w.key, None)
        else:
            FORM["fixed"][w.key] = v
    first = (ANY, "As it comes", "The number decides", 0)
    if w.what == "count":
        items = [first] + [(f"N{i}", str(i) if i else "None", f"{w.words}: {i}", i + 1) for i in range(w.hi + 1)]
        return EnumProperty(name=w.words, items=items, description=f"{w.tip} As it comes: the number decides",
                            **_over(lambda _s: int(FORM["fixed"].get(w.key, -1)) + 1, lambda s, i: hold(s, i - 1 if i else None)))
    if w.what == "tick":
        items = [first, ("YES", "Yes", f"{w.words}: always there", 1), ("NO", "No", f"{w.words}: never there", 2)]
        return EnumProperty(name=w.words, items=items, description=f"{w.tip} As it comes: the number decides",
                            **_over(lambda _s: {None: 0, True: 1, False: 2}[FORM["fixed"].get(w.key)], lambda s, i: hold(s, (None, True, False)[i])))
    keys = [None] + [c[0] for c in w.choices]
    items = [first] + [(c, name, f"{w.words}: {name}", i) for i, (c, name) in enumerate(w.choices, 1)]
    return EnumProperty(name=w.words, items=items, description=f"{w.tip} As it comes: the number decides",
                        **_over(lambda _s: keys.index(FORM["fixed"].get(w.key)) if FORM["fixed"].get(w.key) in keys else 0, lambda s, i: hold(s, keys[i])))


_SIZES = [(k, SIZE_WORDS[k], f"A {SIZE_WORDS[k].lower()} one. The free place for your machine grows with it, and with the machine", i) for i, k in enumerate(G.SIZES)]

MAKER_PROPS = {
    "area_pick": StringProperty(name="Picked piece", description="The surface, quay or fence picked in the list: its settings show below it", options={"HIDDEN"}),
    "area_size": EnumProperty(name="Size", items=_SIZES, description="How big the area is",
                              **_over(lambda _s: G.SIZES.index(FORM["size"]), lambda _s, i: FORM.update(size=G.SIZES[i]))),
    "area_number": StringProperty(name="Number", maxlen=12, description="The area's number: the same number with the same kind, size and wishes gives the same area on "
                                  "every PC. Type one and press Generate", **_over(number_now, lambda _s, v: FORM.update(text=v.strip() or None))),
    "area_busy": IntProperty(name="Quiet to busy", min=0, max=100, subtype="PERCENTAGE", description="How much is going on: lorries, forklifts and people at work. "
                             "The place itself stays the same. 0 = nobody is there. Press Generate to see it",
                             **_over(lambda _s: int(FORM["fixed"].get("busy", 50)), lambda _s, v: FORM["fixed"].update(busy=int(v)))),
    "area_keep": BoolProperty(name="Keep my workshop", description="The buildings you made stay where they are, and the area is laid round them. Off: the area's "
                              "own buildings take their place", **_over(lambda _s: bool(FORM["keep"]), lambda _s, v: FORM.update(keep=bool(v)))),
    **{"area_w_" + w.key: _wish_field(w) for w in G.WISHES},
    "area_surface": _f(EnumProperty, "surface", "Made of", "What the surface is made of", "concrete", _TOP),
    "area_edge": _f(EnumProperty, "edge", "Edge", "What runs round the surface", "none", _EDGE),
    "area_drain": _f(EnumProperty, "drain", "Rain runs", "Where the rain runs off the surface", "side", _DRAIN),
    "area_z": shown_in(_f(FloatProperty, "z", "Height", "The height of its middle. The ground round it follows with a bank", 0.0, min=-500.0, max=500.0, **_LEN), "distance"),
    "area_wall": _f(EnumProperty, "wall", "Wall", "What the quay's wall is made of", "concrete", _WALL),
    "area_top": shown_in(_f(FloatProperty, "top", "Top", "The height of the quay's top", 0.0, min=-500.0, max=500.0, **_LEN), "distance"),
    "area_level": shown_in(_f(FloatProperty, "level", "Water level", "Where the water stands at this quay: its ladders and its marks follow. The sea's own level is under "
                              "Scene & Render", -1.5, min=-500.0, max=500.0, **_LEN), "distance"),
    "area_depth": shown_in(_f(FloatProperty, "depth", "Depth", "How far the bed lies under the quay's top", 6.0, min=0.5, max=40.0, **_LEN), "distance"),
    "area_bollards": shown_in(_f(FloatProperty, "bollards", "Bollards every", "How far apart the bollards stand. 0 = none", 20.0, min=0.0, max=200.0, **_LEN), "distance"),
    "area_fenders": shown_in(_f(FloatProperty, "fenders", "Fenders every", "How far apart the fenders hang. 0 = none", 10.0, min=0.0, max=200.0, **_LEN), "distance"),
    "area_ladders": shown_in(_f(FloatProperty, "ladders", "Ladders every", "How far apart the ladders are. 0 = none", 30.0, min=0.0, max=500.0, **_LEN), "distance"),
    "area_style": _f(EnumProperty, "style", "Kind", "What the fence is made of", "mesh", _STYLE),
    "area_height": shown_in(_f(FloatProperty, "height", "Height", "How high the fence stands over the ground", 2.0, min=0.5, max=10.0, **_LEN), "distance"),
}


# =====================================================================================================================
# the buttons: Generate
# =====================================================================================================================

def _run(op, context, work) -> set:
    """Generate, Again or Back; shapes of vehicles this PC has never made come first, with their progress in the bar at the bottom."""
    from . import vehicle_ahead
    specs = vehicles_of(context.scene, work.__name__)
    late = bool(specs) and not bpy.app.background and bool(vehicle_ahead.ahead.missing(specs, vehicle_ahead.folder()))

    def now(op, context) -> set:
        done = _now(op, context, work)
        if late and "FINISHED" in done:                    # (from the bar's own operator: no undo step comes with it)
            from .ops_panels import undo_step
            undo_step("Generate a place")
        return done
    return vehicle_ahead.when_ready(op, context, specs, now, "vehicles")


def _now(op, context, work) -> set:
    try:
        line = work(context.scene)
    except ERRORS as exc:
        SAID.update(text=" ".join(str(exc).split()), bad=True)
        op.report({"ERROR"}, SAID["text"])
        maker_window.redraw()
        return {"CANCELLED"}
    SAID.update(text=line, bad=False)
    op.report({"INFO"}, line)
    if not bpy.app.background and maker_window.window() is not None:
        maker_window.frame()
        box = M.place(context.scene)
        if box is not None:
            maker_window.look_down(*box)
    maker_window.redraw()
    return {"FINISHED"}


def _ask(op, context, event, confirm: str) -> set:
    title, text = would_lose(context.scene)
    if text and not bpy.app.background:
        return context.window_manager.invoke_confirm(op, event, title=title, message=text, confirm_text=confirm, icon="WARNING")
    return op.execute(context)


class FRESING_OT_area_page(bpy.types.Operator):
    """Generate a whole place round your machine: an industrial yard, a quay or a field with a road, with its ground, buildings,
    roads and plants. Your machine stays where it is. The second press closes this page"""

    bl_idname = "fresing.area_page"
    bl_label = "Generate a yard, quay or field…"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        OPEN["on"] = not OPEN["on"]
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_area_kind(bpy.types.Operator):
    """Pick what Generate makes"""

    bl_idname = "fresing.area_kind"
    bl_label = "Pick a kind of area"
    bl_options = {"INTERNAL"}

    kind: StringProperty(default="yard", options={"SKIP_SAVE", "HIDDEN"}, description="The kind to pick")

    @classmethod
    def description(cls, context, properties):
        return {"yard": "An industrial yard: a hall, sometimes a store, a fenced concrete yard with a gate on the road, a store, bays, vehicles and people at work",
                "quay": "A quay: the sea, a quay wall with bollards and fenders, a crane on rails or room for heavy lifts, a hall, a ship alongside and a road in",
                "field": "Open country with a gravel place in it: a building site, a lay-down area or a farm, hills, a road and trees round it",
                }.get(getattr(properties, "kind", ""), "") + ". Then press Generate"

    def execute(self, context):
        _fill(context.scene)
        if self.kind in G.KINDS:
            FORM["kind"] = self.kind
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_area_generate(bpy.types.Operator):
    """Makes the area round your machine from the kind, the size and the number above. Your machine stays where it stands. What would be
    replaced is asked first; Ctrl+Z takes it back"""

    bl_idname = "fresing.area_generate"
    bl_label = "Generate"
    bl_options = {"REGISTER", "UNDO"}

    def invoke(self, context, event):
        return _ask(self, context, event, "Generate")

    def execute(self, context):
        return _run(self, context, generate)


class FRESING_OT_area_again(bpy.types.Operator):
    """Another one: the next number, with what you hold kept. Back brings this one back"""

    bl_idname = "fresing.area_again"
    bl_label = "Again"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and M.record(context.scene) is not None

    def invoke(self, context, event):
        return _ask(self, context, event, "Again")

    def execute(self, context):
        return _run(self, context, again)


class FRESING_OT_area_back(bpy.types.Operator):
    """The area from before the last Generate or Again"""

    bl_idname = "fresing.area_back"
    bl_label = "Back"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and back_to(context.scene) is not None

    def invoke(self, context, event):
        return _ask(self, context, event, "Back")

    def execute(self, context):
        return _run(self, context, back)


class FRESING_OT_area_workshop(bpy.types.Operator):
    """Puts the picked building – none picked: the biggest – on level ground of its own on your terrain, and lays a road to its main door: from
    the nearest road, or from the edge of the ground when there is none. Pressed again it lays them anew"""

    bl_idname = "fresing.area_workshop"
    bl_label = "Put this workshop on my terrain"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        from . import maker_site
        sc = context.scene
        return sc is not None and maker_site.terrain(sc) is not None and bool(maker_site.buildings(sc))

    def execute(self, context):
        from . import maker_site
        sc = context.scene
        kind, b = maker_site.picked(sc)
        try:
            line = M.workshop_down(sc, b.id if kind == "bld" and b is not None else None)
        except ERRORS as e:
            self.report({"ERROR"}, " ".join(str(e).split()))
            return {"CANCELLED"}
        self.report({"INFO"}, line)
        maker_window.redraw()
        return {"FINISHED"}


# =====================================================================================================================
# the buttons: the pieces
# =====================================================================================================================

class FRESING_OT_area_pick(bpy.types.Operator):
    """Picks this piece: its settings show under the list"""

    bl_idname = "fresing.area_pick"
    bl_label = "Pick a surface, quay or fence"
    bl_options = {"REGISTER", "UNDO"}

    pid: StringProperty(default="", options={"SKIP_SAVE", "HIDDEN"}, description="The piece to pick")

    def execute(self, context):
        context.scene.fresing.maker.area_pick = self.pid
        psay("")
        maker_window.redraw()
        return {"FINISHED"}


class _Picked:
    @classmethod
    def poll(cls, context):
        return context.scene is not None and picked(context.scene) is not None


class FRESING_OT_area_remove(_Picked, bpy.types.Operator):
    """Takes the picked piece away; the ground under it comes back as you made it. Ctrl+Z brings it back"""

    bl_idname = "fresing.area_remove"
    bl_label = "Remove"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        sc = context.scene
        st = picked(sc)
        name = name_of(sc, st)
        M.remove(sc, st.id)
        psay(f"{name} removed")
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_area_turn(_Picked, bpy.types.Operator):
    """Turns the picked piece round its middle. Type another angle in the box that opens at the bottom left"""

    bl_idname = "fresing.area_turn"
    bl_label = "Turn"
    bl_options = {"REGISTER", "UNDO"}

    angle: FloatProperty(name="Turn", default=math.radians(15.0), min=-math.pi, max=math.pi, subtype="ANGLE", unit="ROTATION", options={"SKIP_SAVE"},
                         description="How far it turns, seen from above")

    def execute(self, context):
        sc = context.scene
        st = picked(sc)
        try:
            M.move(sc, st.id, 0.0, 0.0, math.degrees(self.angle))
            psay("")
        except ERRORS as e:
            psay(str(e), True)
            self.report({"ERROR"}, PSAID["text"])
            return {"CANCELLED"}
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_area_no_gates(_Picked, bpy.types.Operator):
    """Closes the picked fence: its gates go"""

    bl_idname = "fresing.area_no_gates"
    bl_label = "Take the gates out"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        st = picked(context.scene) if context.scene is not None else None
        return st is not None and st.KIND == "fence" and bool(st.gates)

    def execute(self, context):
        sc = context.scene
        M.change(sc, picked(sc).id, gates=())
        maker_window.redraw()
        return {"FINISHED"}


WORDS = {"SURFACE": "Click the surface's corners · the first one again or Enter closes it · Backspace: back · Esc stops",
         "FENCE": "Click the fence's corners · Enter ends it, the first corner again closes it · Backspace: back · Esc stops",
         "QUAY": "Click along the quay's edge, Enter ends it, then click where the water is · Backspace: back · Esc stops",
         "MOVE": "Click a point of it, then where that point goes · Esc stops",
         "GATE": "Click on the picked fence where the gate goes; on a gate: it goes away · Esc stops"}
GATE_WIDE = 6.0


def draw_piece(scene, kind: str, pts: list, closed: bool = False, water=None) -> str:
    """A drawn line made a piece; its id."""
    t = M.terrain(scene)
    if kind == "SURFACE":
        st = A.surface(t, pts, "concrete")
    elif kind == "FENCE":
        st = A.Fence(points=tuple(pts), closed=closed, id=A.new_id(t, "fence"))
        T._checked(st)
    else:
        from . import maker_water
        level = maker_water.sea_level(scene)
        st = A.quay(t, pts, water, level=level)
    pid = M.add(scene, st)
    scene.fresing.maker.area_pick = pid
    return pid


def gate_at(scene, x: float, y: float) -> str:
    """A gate in the picked fence at the point of its line nearest to (x, y); one that is there goes away. In words."""
    st = picked(scene)
    s = A.nearest(st.points, x, y, st.closed)
    left = tuple(g for g in st.gates if not g[0] - g[1] / 2 <= s <= g[0] + g[1] / 2)
    if len(left) < len(st.gates):
        M.change(scene, st.id, gates=left)
        return "The gate is gone"
    at = A.along(st.points, st.closed)
    i = min(max(int(np.searchsorted(at, s, side="right")) - 1, 0), len(at) - 2)
    room = at[i + 1] - at[i]
    wide = min(GATE_WIDE, room - 1.0)
    if wide < 1.0:
        raise A.AreaError("This side of the fence is too short for a gate")
    s = min(max(s, at[i] + wide / 2 + 0.1), at[i + 1] - wide / 2 - 0.1)
    M.change(scene, st.id, gates=tuple(st.gates) + ((round(s, 3), round(wide, 3), "slide", 1.0),))
    return "The gate stands in the fence, open"


class FRESING_OT_area_draw(OW._WaterTool, bpy.types.Operator):
    """Clicks in the window's view make a surface, a fence or a quay, move the picked one, or put a gate in a fence"""

    bl_idname = "fresing.area_draw"
    bl_label = "Draw"
    bl_options = set()                       # no UNDO: every finished change pushes its own step (task 0565)

    kind: EnumProperty(
        name="Clicks", default="SURFACE", options={"SKIP_SAVE"}, description="What the clicks make",
        items=[("SURFACE", "Surface…", "Click the corners of a paved surface; the first one again, or Enter, closes it. The ground under it is made even"),
               ("QUAY", "Quay…", "Click along the edge of a quay, press Enter, then click on the side of the water. The bed in front of it is dug"),
               ("FENCE", "Fence…", "Click the corners of a fence; Enter ends it, the first corner again closes it. It follows the ground"),
               ("MOVE", "Move…", "Click a point of the picked piece, then where that point goes"),
               ("GATE", "Gate…", "Click on the picked fence: a gate comes there. Click on a gate: it goes away")])

    @classmethod
    def description(cls, context, properties):
        it = cls.bl_rna.properties["kind"].enum_items.get(getattr(properties, "kind", "SURFACE"))
        return f"{it.description}. Esc stops, Ctrl+Z takes it back"

    def invoke(self, context, _event):
        sc = context.scene
        st = picked(sc)
        if self.kind == "MOVE" and st is None or self.kind == "GATE" and (st is None or st.KIND != "fence"):
            self.report({"INFO"}, "Pick a fence in the list first" if self.kind == "GATE" else "Pick a piece in the list first")
            return {"CANCELLED"}
        self._pts, self._made, self._side = [], 0, False
        out = self.begin(context, WORDS[self.kind])
        if out == {"RUNNING_MODAL"}:
            OW._TOOL["kind"] = f"AREA {self.kind}"
        return out

    def _show(self, mouse=None) -> None:
        up = OW.LIFT
        pts = [*self._pts, *([mouse] if mouse is not None and not self._side else [])]
        OW._TOOL.update(line=[(p[0], p[1], p[2] + up) for p in pts], dots=[(p[0], p[1], p[2] + up) for p in ([mouse] if self._side and mouse else self._pts)],
                        closed=self.kind == "SURFACE")
        maker_window.redraw()

    def _done(self, context, fn, message: str) -> bool:
        from . import ops_panels
        try:
            text = fn()
        except ERRORS as e:
            psay(str(e), True)
            maker_window.say(f"{e} · Esc stops", bad=True)
            return False
        self._made += 1
        self._pts, self._side = [], False
        psay("")
        ops_panels.undo_step(message)
        maker_window.say(f"{text} · {WORDS[self.kind]}")
        self._show()
        return True

    def _end_line(self, context, closed: bool = False, water=None) -> None:
        sc, pts = context.scene, [p[:2] for p in self._pts]
        what = {"SURFACE": "Draw a surface", "FENCE": "Draw a fence", "QUAY": "Draw a quay"}[self.kind]

        def make():
            draw_piece(sc, self.kind, pts, closed, water)
            return name_of(sc, picked(sc))
        self._done(context, make, what)

    def _click(self, context, p) -> set:
        sc = context.scene
        if self.kind == "GATE":
            self._done(context, lambda: gate_at(sc, *p[:2]), "Gate in the fence")
        elif self.kind == "MOVE":
            if not self._pts:
                self._pts = [p]
                self._show(p)
            else:
                a = self._pts[0]

                def go():
                    M.move(sc, picked(sc).id, p[0] - a[0], p[1] - a[1])
                    return "Moved"
                if self._done(context, go, "Move a piece of the yard"):
                    return self.finish("FINISHED")
        elif self._side:
            self._end_line(context, water=p[:2])
        elif len(self._pts) >= 3 and self.kind != "QUAY" and self.pixels(self._pts[0], p) <= OW.CLOSE_PX:
            self._end_line(context, closed=True)
        elif not self._pts or math.dist(self._pts[-1], p) > 1e-3:
            self._pts.append(p)
            maker_window.say(f"{plural(len(self._pts), 'corner')} · " + WORDS[self.kind])
            self._show(p)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if self.gone() or self._end_asked:
            return self.finish("FINISHED" if self._made else "CANCELLED")
        if event.type in OW.NAVIGATE or event.type.startswith("NDOF"):
            return {"PASS_THROUGH"}
        if OW._undo_key(event):
            if self._pts:
                maker_window.say("Backspace goes one corner back; Esc stops")
                return {"RUNNING_MODAL"}
            return {"PASS_THROUGH"}
        press = event.value == "PRESS"
        if event.type in {"ESC", "RIGHTMOUSE"} and press:
            if self._pts:
                self._pts, self._side = [], False
                self._show()
                maker_window.say(WORDS[self.kind])
                return {"RUNNING_MODAL"}
            return self.finish("FINISHED" if self._made else "CANCELLED")
        if event.type == "BACK_SPACE" and press:
            if self._side:
                self._side = False
            elif self._pts:
                self._pts.pop()
            self._show()
            maker_window.say(WORDS[self.kind])
            return {"RUNNING_MODAL"}
        if event.type in {"RET", "NUMPAD_ENTER"} and press and self.kind in ("SURFACE", "FENCE", "QUAY") and not self._side:
            need = 3 if self.kind == "SURFACE" else 2
            if len(self._pts) < need:
                maker_window.say(f"It needs {need} corners · " + WORDS[self.kind], bad=bool(self._pts))
            elif self.kind == "QUAY":
                self._side = True
                maker_window.say("Now click where the water is · Backspace: back · Esc stops")
            else:
                self._end_line(context)
            return {"RUNNING_MODAL"}
        if event.type not in OW.MOVES and event.type != "LEFTMOUSE":
            return {"RUNNING_MODAL"}
        p = self.ground(event)
        if p is None:
            return {"PASS_THROUGH"} if event.type == "LEFTMOUSE" else {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE":
            return self._click(context, p) if press else {"RUNNING_MODAL"}
        if self._pts:
            self._show(p)
        return {"RUNNING_MODAL"}


CLASSES = (FRESING_OT_area_page, FRESING_OT_area_kind, FRESING_OT_area_generate, FRESING_OT_area_again, FRESING_OT_area_back, FRESING_OT_area_workshop,
           FRESING_OT_area_pick, FRESING_OT_area_remove, FRESING_OT_area_turn, FRESING_OT_area_no_gates, FRESING_OT_area_draw)


# =====================================================================================================================
# the tour's and the PC check's area
# =====================================================================================================================

TEST = ("yard", "S", "2")


def set_up_test(scene) -> str:
    """The tour's / PC check's area: an industrial yard, small, number 2, round the model. Returns the page's line."""
    forget()
    scene.fresing.maker.tab = "OUTDOOR"
    OPEN["on"] = True
    _fill(scene)                                          # (what stands there now is read first, then the test's choice)
    FORM.update(kind=TEST[0], size=TEST[1])
    return generate(scene, TEST[2])


def check_test(scene) -> str:
    """The test area in numbers; raises when it is not the one its number stands for."""
    r = M.record(scene)
    if r is None:
        raise RuntimeError("there is no generated yard in the project")
    if (r["kind"], str(r["number"])) != (TEST[0], TEST[2]):
        raise RuntimeError(f"it is a {r['kind']} with number {r['number']}, not a {TEST[0]} with number {TEST[2]}")
    hand = M.by_hand(scene)
    if hand:
        raise RuntimeError("the yard is not as its number makes it: " + ", ".join(hand))
    cars, people = len(M._driven_in(scene)), sum(1 for o in M._things(scene) if o.get("fr_prop") == "PERSON")
    if not cars or not people:
        raise RuntimeError(f"nobody works on the yard: {plural(cars, 'vehicle')}, {plural(people, 'person', 'people')}")
    return (f"industrial yard, number {r['number']}: {plural(len(r['buildings']), 'building')}, {plural(len(M.pieces(scene)), 'piece')} of ground, "
            f"surface and fence, {plural(len(M._things(scene)), 'thing')}, {plural(cars, 'vehicle')}, {plural(people, 'person', 'people')}")


def test_camera(scene, name: str = "Generated yard"):
    """From above the corner by the road, the whole place in the picture."""
    from mathutils import Vector

    from . import cameras
    at = Vector(M.record(scene)["at"])
    cam = cameras.add_camera(scene, "HIGH", 30.0, name)
    eye = at + Vector((52.0, -62.0, 38.0))
    cam.matrix_world = (at + Vector((-2.0, 6.0, 0.0)) - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.matrix_world.translation = eye
    return cam
