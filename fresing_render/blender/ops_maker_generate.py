"""**Generate…** in the Surroundings maker (task 0860b): a kind, a size and a number → a whole workshop round the machine;
Again, Back, only the looks, only the things, and the wishes that hold whatever the number. The page is
``ui_maker_generate.py``, the generator ``core/workshop_gen`` (0860a, frozen), several halls on a site
``core/workshop_halls``.

**One hall is meant** (``target``): on the Outdoor tab's step Buildings the picked building – nothing picked = a further
one beside those there –, on the Workshop tab the building of the picked room, else the machine's, else the biggest.

**The form** (``FRMakerGenerate`` on the window manager) keeps nothing in the project: its fields read and write ``FORM``, a
plain dict, filled again from the hall's own record whenever another hall is meant or it changed (an undo, Again).

**Every button is one undo step** and goes through ``_put_down``: the hall is taken out of the site, the new one worked
out, moved where the old one stood (round the machine when one stands there), put back, and only its parts are made. What
was changed by hand is asked about first (``would_lose``), and only when something would really be lost.
"""

from __future__ import annotations

import json
import math
import re

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty

from ..core import bg_workshop as BG
from ..core import workshop as W
from ..core import workshop_gen as G
from ..core import workshop_halls as H
from ..core import workshop_kinds as K
from ..core import workshop_presets as P
from ..core import workshop_site as S
from ..core.words import plural
from . import maker_site as MS
from . import maker_workshop as MW
from . import units_fields as UF

ERRORS = MS.ERRORS + (W.WorkshopError,)
OPEN = {"on": False}                                # the page is shown in place of the Simple page's form
FORM: dict = {}                                     # what the page's fields hold
SAID = {"text": "", "bad": False, "ws": ""}         # the page's line, and the workshop's text it was said for
BACK: dict = {}                                     # {hall's building id: [(what, its record before)]}, this session
BACK_MOST = 50
TYPED = "T"
DEFAULTS = {"length": 36.0, "width": 20.0, "eaves": 7.0, "pitch": 10.0, "roof_lights": 1, "doors": 2,
            "door_width": 4.0, "door_height": 4.5}


def _blank() -> dict:
    return {"kind": "machine", "size": "M", "text": None, "hold": {}, "val": {}, "key": None}


def forget() -> None:
    FORM.clear()
    FORM.update(_blank())
    BACK.clear()
    SAID.update(text="", bad=False, ws="")


FORM.update(_blank())


# ------------------------------------------------------------------------------------------------- which hall is meant

def outdoor(scene) -> bool:
    return scene.fresing.maker.tab == "OUTDOOR"


def target(scene):
    """The building the page works on, or None: a new one."""
    bs = MS.buildings(scene)
    if not bs:
        return None
    if outdoor(scene):
        kind, b = MS.picked(scene)
        return b if kind == "bld" else None
    b = _of_pick(scene, bs)
    if b is not None:
        return b
    held = [q for q in bs if MS.machines_in(scene, q)]
    return held[0] if held else max(bs, key=lambda q: q.area)


def _of_pick(scene, bs):
    kind, _, ident = (scene.fresing.maker.pick or "").partition(" ")
    if not ident:
        return None
    if kind == "opening":
        ident, kind = next((o.wall for o in MW.get(scene).openings if o.id == ident), ""), "wall"
    return next((b for b in bs if ident in (b.rooms if kind == "room" else b.walls if kind == "wall" else ())), None)


_HALL: dict = {"ws": None, "halls": []}


def hall(scene):
    """The generated hall that is meant (``core.workshop_halls.Hall``), or None. Asked at every redraw: the site's halls
    are read once per change of the workshop."""
    b = target(scene)
    ws = MW.get(scene)
    if b is None or ws is None:
        return None
    if _HALL["ws"] is not ws:
        _HALL.update(ws=ws, halls=H.halls(ws, MS.buildings(scene)))
    return next((h for h in _HALL["halls"] if h.id == b.id), None)


def _fill(scene) -> None:
    """The form shows the hall that is meant – its kind, size, number and wishes – as soon as it is another one."""
    h = hall(scene)
    key = json.dumps([h.id, h.rec], sort_keys=True) if h is not None else ""
    if FORM["key"] == key:
        return
    FORM["key"] = key
    FORM["text"] = None
    if h is None:
        return
    fixed = dict(h.rec["fixed"])
    FORM["kind"], FORM["size"] = h.rec["kind"], h.rec["size"]
    FORM["val"].update(fixed)
    if "length" in fixed and "width" in fixed:
        FORM["size"] = TYPED
    FORM["hold"] = {k: True for k in fixed if k not in ("length", "width")}


# --------------------------------------------------------------------------------------------------- the form's values

def plan_size(kind: str, size: str) -> tuple:
    """(length, width) in metres a kind of that size has when nothing is typed (about: the dice move it a little)."""
    T = K.table()[kind]
    n, wide = T["size"][size]
    return (float(n) * (T["bay"] or 1.0), float(wide))


def _nearest(kind: str, length: float, width: float) -> str:
    """The size whose ground plan is nearest to the typed one: how many doors, how strong a crane it gets."""
    area = max(length * width, 0.01)

    def off(size):
        a, b = plan_size(kind, size)
        return abs(math.log(a * b / area))
    return min(K.SIZES, key=off)


def _value(key: str):
    v = FORM["val"].get(key)
    if v is None and key in ("length", "width"):
        size = FORM["size"] if FORM["size"] in K.SIZES else "M"
        return plan_size(FORM["kind"], size)[key == "width"]
    if v is None:
        lo, hi = K.table()[FORM["kind"]]["limits"].get(key, (None, None))
        v = DEFAULTS.get(key, 0.0)
        v = v if lo is None else min(max(v, lo), hi)
    return v


def _set_value(key: str, v) -> None:
    FORM["val"][key] = v


def _set_hold(key: str, on: bool) -> None:
    """Held from now on: it starts from what the hall that stands has."""
    if on and not FORM["hold"].get(key):
        scene = bpy.context.scene
        h = hall(scene)
        if h is not None and h.rec["kind"] == FORM["kind"]:
            got = H.came(H.pull(MW.get(scene), h)[0]).get(key)
            if got is not None:
                FORM["val"][key] = got
        FORM["val"].setdefault(key, _value(key))
    FORM["hold"][key] = bool(on)


def fixed() -> dict:
    """The wishes as ``workshop_gen.make`` takes them."""
    out = {k: FORM["val"][k] for k, on in FORM["hold"].items() if on and FORM["val"].get(k) is not None}
    if FORM["size"] == TYPED:
        out.update(length=round(float(_value("length")), 3), width=round(float(_value("width")), 3))
    return out


def size_now() -> str:
    if FORM["size"] != TYPED:
        return FORM["size"]
    return _nearest(FORM["kind"], float(_value("length")), float(_value("width")))


def number_now(scene) -> str:
    """The number in the field: what was typed, else the hall's own, else the next one no hall has."""
    if FORM["text"] is not None:
        return FORM["text"]
    h = hall(scene)
    if h is not None:
        return G.number_text(h.rec)
    ws = MW.get(scene)
    have = {q.rec["seed"] for q in H.halls(ws, MS.buildings(scene))} if ws is not None else set()
    n = 1
    while n in have:
        n += 1
    return str(n)


def held_words() -> str:
    n = sum(1 for on in FORM["hold"].values() if on)
    return f"{plural(n, 'wish', 'wishes')} held" if n else "all as they come"


# ------------------------------------------------------------------------------------------------ what would be lost

def would_lose(scene, what: str = "everything") -> tuple:
    """(title, sentence) of the question before the hall that is meant is replaced; ("", "") = nothing is lost."""
    ws, b = MW.get(scene), target(scene)
    if ws is None:
        if MW.has_workshop(scene):
            return "Replace the workshop?", "The workshop in this project cannot be read. The new one takes its place."
        return "", ""
    if b is None:
        if outdoor(scene) or not ws.walls or MS.buildings(scene):
            return "", ""
        n = plural(len(ws.walls), "wall")
        return "Replace what you drew?", f"You drew {n} by hand. The generated workshop takes their place."
    h = hall(scene)
    if h is None:
        if BG.record(ws) is not None and not BG.touched(ws):
            return "", ""                              # (the one-click hall as it was made: nobody's work)
        return f"Replace the {b.name}?", (f"The {b.name} was drawn by hand or made another way ({H.by_hand(ws, b)}). The "
                                          "generated workshop takes its place.")
    groups, words = H.changed(H.pull(ws, h)[0])
    if what == "everything" and groups:
        return "Replace your changes?", f"You {H.listed(words)}. The new workshop would not have that."
    if what in groups:
        return "Replace your changes?", ("You picked other looks yourself. Only the looks would replace them."
                                         if what == "looks" else
                                         "You moved the things inside yourself. Only the things would replace them.")
    return "", ""


# ----------------------------------------------------------------------------------------------------------- the work

def _boxes(scene) -> list:
    """[(machine's root, its box (x0, y0, x1, y1, how high it reaches over its feet))]."""
    from . import logic, machine_floor as MF, maker_looks_floors as LF
    LF.footprints(scene)
    try:
        lo, hi = logic.cached_bounds(scene)
        lo, hi = [float(v) for v in lo], [float(v) for v in hi]
    except Exception:  # noqa: BLE001 – no size: the machine's middle counts
        lo = hi = None
    out = []
    for r in MF.roots(scene):
        box = LF.kept_box(r)
        if box is not None:
            q = LF.outline(r, box)
            x, y = [p[0] for p in q], [p[1] for p in q]
            flat = (min(x), min(y), max(x), max(y))
        else:
            t = r.matrix_world.translation
            flat = (t.x, t.y, t.x, t.y)
        out.append((r, flat + ((hi[2] - lo[2]) if lo is not None else 0.0,)))
    return out


def _round(boxes: list) -> tuple:
    return tuple(min(b[i] for b in boxes) for i in (0, 1)) + tuple(max(b[i] for b in boxes) for i in (2, 3, 4))


def _own_name(name: str) -> bool:
    """A name the generator gave (its own words, with or without a number): not one the user typed."""
    words = {"Hall"} | {T["words"] for T in K.table().values()}
    return re.sub(r" \d+$", "", name or "") in words


def _ids(scene, b) -> dict:
    h = H.hall_of(MW.get(scene), b.id) if b is not None else None
    return h.ids if h is not None else {}


def _named(new, rest, kind: str, was: str) -> None:
    room = new.rooms[0]
    if was and not _own_name(was):
        room.name = was
        return
    base, have, n = K.table()[kind]["words"], {r.name for r in rest.rooms}, 2
    room.name = base
    while room.name in have:
        room.name, n = f"{base} {n}", n + 1


def _site_without(scene, b) -> tuple:
    """(the hall as the generator knows it or None, the site without the building ``b``)."""
    ws = MW.get(scene)
    if ws is None:
        return None, W.Workshop(name="Workshop")
    if b is None:
        rest = MW.copy(scene)
        if not outdoor(scene) and not MS.buildings(scene):    # only loose walls: they give way (it was asked)
            rest = W.Workshop(name=rest.name, plan=rest.plan, yards=rest.yards)
        return None, rest
    h = H.hall_of(ws, b.id)
    if h is not None:
        return H.pull(ws, h)
    rest = MW.copy(scene)
    H.remove(rest, S.building_of(rest, b.rooms[0]))
    if not rest.rooms:                                    # where it came from is told of the hall that goes
        from . import maker_presets
        for k in (BG.KEY, maker_presets.SOURCE_KEY):
            rest.more.pop(k, None)
    return None, rest


def _stand(scene, new, rest, b, sub, free: list, inside: list) -> tuple:
    """``new`` where it goes: (the workshop moved there, its floor's level or None = fitted to the ground)."""
    if sub is not None:                                   # Again: where the old one stands
        (mx, my, turn), (x, y, t0) = G._frame_of(new), G._frame_of(sub)
        new = G._moved(new, (mx, my), t0 - turn if abs(t0 - turn) > 1e-7 else 0.0, (x, y))
        return (H.keep_round(new, _round(inside)) if inside else new), b.level
    if inside:
        return H.round_machine(new, _round(inside)), b.level
    if b is not None:
        turn = MS.direction(b)
        return G._moved(new, P.main_room_middle(new), turn, b.middle), b.level
    if free:
        got = H.round_machine(new, _round(free))
        if not H.in_the_way(rest, got):
            return got, None
    if not rest.rooms and not S.yards(rest) and not free:
        return G._moved(new, P.main_room_middle(new), 0.0, (0.0, 0.0)), None
    from ..core import site_move as M
    t = MS.terrain(scene)
    spots = [w for w in H.places(rest, new, tuple(box for box in free))]
    good = [w for w in spots if t is None or not M.stands_on(t, w, S.buildings(w)[0])]
    return (good or spots)[0], None


def _put_down(scene, made, sub, rest, b) -> str:
    """The generated workshop into the scene. Returns its building's id."""
    boxes = _boxes(scene)
    held = {q.id: {r.name for r in MS.machines_in(scene, q)} for q in MS.buildings(scene)}
    mine = held.get(b.id, set()) if b is not None else set()
    others = {n for k, names in held.items() if b is None or k != b.id for n in names}
    inside = [box for r, box in boxes if r.name in mine]
    free = [box for r, box in boxes if r.name not in mine and r.name not in others]
    new, level = _stand(scene, made.ws, rest, b, sub, free, inside)
    rec = new.more[G.KEY]
    _named(new, rest, rec["kind"], sub.rooms[0].name if sub is not None else "")
    ws, h = H.put(rest, new, _ids(scene, b))
    if level is None:
        t = MS.terrain(scene)
        level = S.fit_level(t, h.building).level if t is not None else 0.0
    S.set_level(ws, h.building, level)
    stops = [p for p in W.check(ws) if p.stops and not rest.rooms]
    if stops:
        raise MW.WorkshopError(stops[0].sentence(MW._show))
    _store(scene, ws, h)
    return h.id


def _store(scene, ws, h) -> None:
    before = MW.get(scene)
    if before is None:
        MW.new_from(scene, ws)
        return
    det = MW.detail(scene)
    was = set(W.part_names(before, detail=det))
    names = set(W.part_names(ws, detail=det))
    alone = W.from_data(W.to_data(ws))                    # the site without the hall: what stays as it is
    H.remove(alone, S.building_of(alone, h.building.rooms[0]))
    names -= set(W.part_names(alone, detail=det)) - {"markings"}
    meets = {y["id"]: S.meets(before, y["points"]) for y in S.yards(before)}
    names |= MS._follow_yards(scene, meets, ws)
    MW._settle(scene, before, ws)
    with MW.one_bin():
        MW.rebuild(scene, ws, names, was)
    MW._plan_follows(scene)


def _line(scene, made, bid: str) -> str:
    """The page's line: what was made, and what the user had asked for that did not fit."""
    show = MW._show
    b = MS.building(scene, bid)
    rec = made.ws.more[G.KEY]
    room = made.ws.rooms[0]
    A, B, D = (made.ws.nodes[k] for k in "ABD")
    text = (f"{b.name if b is not None else 'Workshop'}, number {G.number_text(rec)}: "
            f"{show(math.dist(A, B), 'distance')} × {show(math.dist(A, D), 'distance')}, eaves "
            f"{show(room.eaves, 'distance')}.")
    left = [q.sentence(show) for q in made.left_out if q.asked]
    if b is not None:
        boxes = [box for r, box in _boxes(scene) if r in MS.machines_in(scene, b)]
        spot = G.spot(H.pull(MW.get(scene), H.hall_of(MW.get(scene), bid))[0]) if boxes else {}
        if boxes and not H.fits(spot, _round(boxes)):
            left.append("The machine is bigger than its free floor: take a larger size.")
    return " ".join([text] + left)


def _entry(rec: dict, what: str) -> tuple:
    return what, json.loads(json.dumps(rec))


def _done(scene, bid: str, rec_was: dict | None, what: str) -> None:
    if rec_was is not None:
        BACK.setdefault(bid, []).append(_entry(rec_was, what))
        del BACK[bid][:-BACK_MOST]
    if outdoor(scene):
        MS.pick(scene, f"bld {bid}")
    else:
        MW.state(scene).pick = f"room {bid}" if len(MS.buildings(scene)) > 1 else ""
    FORM["key"] = None                                    # the form shows what stands now
    _fill(scene)


def _need_open(scene) -> None:
    if MW.locked(scene):
        raise MW.WorkshopError("The Client view is locked: unlock it to change the workshop.")
    if MW.error(scene):
        raise MW.WorkshopError(MW.error(scene))


def generate(scene, number: str | None = None, remember: bool = True) -> str:
    """**Generate**: the page's kind, size, number and wishes → the workshop stands there. Returns the page's line."""
    _need_open(scene)
    _fill(scene)
    n = G.read_number(number_now(scene) if number is None else number)
    b = target(scene)
    made = G.make(FORM["kind"], size_now(), n["number"], MW.detail(scene), fixed(), n["looks"], n["things"], n["rules"])
    sub, rest = _site_without(scene, b)
    bid = _put_down(scene, made, sub, rest, b)
    from . import maker_simple
    off = maker_simple.hall_background_off(scene)
    _done(scene, bid, G.record(sub) if sub is not None and remember else None, "everything")
    line = _line(scene, made, bid)
    return line + (" The one-click hall background is off now." if off else "")


def again(scene, what: str = "everything", number: int | None = None, remember: bool = True) -> str:
    """**Again** / **Only the looks** / **Only the things**: the next number, where the hall stands."""
    _need_open(scene)
    _fill(scene)
    h = hall(scene)
    if h is None:
        raise MW.WorkshopError("Press Generate first: there is no generated workshop here to go on from.")
    if what == "everything":
        n = (h.rec["seed"] + 1) % (G.NUMBERS[1] + 1) if number is None else number
        return generate(scene, str(n), remember)
    b = target(scene)
    sub, rest = H.pull(MW.get(scene), h)
    made = G.again(sub, what, number)
    ws, h2 = H.put(rest, made.ws, h.ids)
    _store(scene, ws, h2)
    _done(scene, h2.id, h.rec if remember else None, what)
    return (f"{b.name}: other {'looks' if what == 'looks' else 'things inside'}, number "
            f"{G.number_text(made.ws.more[G.KEY])}.")


def back_to(scene):
    """(what, the record Back brings back) or None: what this session made before, else the number below."""
    h = hall(scene)
    if h is None:
        return None
    rows = BACK.get(h.id, [])
    while rows and rows[-1][1] == h.rec:                  # (an undo went back there already)
        rows.pop()
    if rows:
        return rows[-1]
    if h.rec["seed"] <= G.NUMBERS[0]:
        return None
    n = h.rec["seed"] - 1
    return "everything", {**h.rec, "seed": n, "looks": n, "things": n}


def back(scene) -> str:
    """**Back**: the workshop from before the last Generate or Again, on the same place."""
    _need_open(scene)
    _fill(scene)
    got = back_to(scene)
    if got is None:
        raise MW.WorkshopError("There is no workshop before this one.")
    what, rec = got
    h = hall(scene)
    if what != "everything" and any(h.rec[k] != rec[k] for k in ("kind", "size", "seed", "fixed")):
        what = "everything"
    if what == "everything":
        FORM.update(kind=rec["kind"], size=rec["size"], hold={k: True for k in rec["fixed"]
                                                             if k not in ("length", "width")})
        FORM["val"].update(rec["fixed"])
        if "length" in rec["fixed"] and "width" in rec["fixed"]:
            FORM["size"] = TYPED
        line = generate(scene, G.number_text(rec), remember=False)
    else:
        line = again(scene, what, rec[what], remember=False)
    if BACK.get(h.id):
        BACK[h.id].pop()
    return line


# ------------------------------------------------------------------------------------------------------------- the form

def _over(read, write) -> dict:
    """get / set of a field over ``FORM`` (Blender takes functions of exactly (self) and (self, value)); the form is that
    of the hall that is meant now."""
    def get(self):
        _fill(bpy.context.scene)
        return read()

    def set_(self, v):
        _fill(bpy.context.scene)
        write(v)
    return {"get": get, "set": set_}


def _over_items(items, read, write) -> dict:
    keys = [i[0] for i in items]
    return _over(lambda: keys.index(read()) if read() in keys else 0, lambda i: write(keys[i]))


KIND_ITEMS = [(k, K.table()[k]["words"], K.table()[k]["tip"], i) for i, k in enumerate(K.ORDER)]
SIZE_ITEMS = [(k, K.SIZE_WORDS[k], f"A {K.SIZE_WORDS[k].lower()} one: how big that is goes with the kind", i)
              for i, k in enumerate(K.SIZES)] + \
             [(TYPED, "Typed", "Type the length and the width below; they hold whatever the number", len(K.SIZES))]
ANY = "ANY"
AS_IT_COMES = "As it comes"


class FRMakerGenerate(bpy.types.PropertyGroup):
    """The page's fields (``_fields``)."""

    __annotations__ = {}


def _set_size(size: str) -> None:
    if size == TYPED and FORM["size"] != TYPED:           # it starts from the size that was picked
        FORM["val"].update(length=_value("length"), width=_value("width"))
        h = hall(bpy.context.scene)
        if h is not None and h.rec["kind"] == FORM["kind"]:
            got = H.came(H.pull(MW.get(bpy.context.scene), h)[0])
            FORM["val"].update({k: got[k] for k in ("length", "width") if k in got})
    elif size != TYPED:
        FORM["val"].pop("length", None)
        FORM["val"].pop("width", None)
    FORM["size"] = size


def pick_kind(kind: str) -> None:
    if bpy.context.scene is not None:
        _fill(bpy.context.scene)                          # first what stands there, then the kind picked over it
    FORM["kind"] = kind
    if FORM["size"] != TYPED:
        FORM["val"].pop("length", None)
        FORM["val"].pop("width", None)


def _choice_items(w) -> list:
    rows = [(ANY, AS_IT_COMES, "The number decides", 0)]
    if w.what == "tick":
        rows += [("YES", "Yes", f"{w.words}: always there", 1), ("NO", "No", f"{w.words}: never there", 2)]
    elif w.what == "crane":
        rows += [("NO", "None", "No overhead crane", 1), ("YES", "One that fits", "A crane by the hall's size", 2),
                 ("TONNES", "Typed", "A crane that lifts what you type beside it", 3)]
    else:
        rows += [(c, t, f"{w.words}: {t}", i) for i, (c, t) in enumerate(w.choices, 1)]
    return rows


def _read_choice(w) -> str:
    v = FORM["val"].get(w.key) if FORM["hold"].get(w.key) else None
    if v is None:
        return ANY
    if isinstance(v, bool):
        return "YES" if v else "NO"
    return "TONNES" if w.what == "crane" else v


def _write_choice(w, pick: str) -> None:
    FORM["hold"][w.key] = pick != ANY
    if pick == ANY:
        return
    if pick == "TONNES":
        v = FORM["val"].get(w.key)
        FORM["val"][w.key] = v if G._is_num(v) else 5.0
    else:
        FORM["val"][w.key] = {"YES": True, "NO": False}.get(pick, pick) if w.what in ("tick", "crane") else pick


def _wish_field(w) -> dict:
    """The page's fields of one wish: a drop-down, or a tick with its number."""
    k = w.key
    if w.what in ("choice", "tick", "crane"):
        items = _choice_items(w)
        return {"w_" + k: EnumProperty(name=w.words, items=items, description=f"{w.tip} {AS_IT_COMES}: the number decides",
                                       **_over_items(items, lambda: _read_choice(w), lambda v: _write_choice(w, v)))}
    out = {"h_" + k: BoolProperty(
        name=w.words, description=f"{w.tip} Ticked: it keeps the value beside it whatever the number; else the number "
                                  "decides", **_over(lambda: bool(FORM["hold"].get(k)), lambda v: _set_hold(k, v)))}
    if w.what == "count":
        out["w_" + k] = IntProperty(name=w.words, min=0, max=40, description=w.tip,
                                    **_over(lambda: int(_value(k)), lambda v: _set_value(k, int(v))))
        return out
    kw = {"min": 2.0, "max": 45.0, "precision": 1} if w.what == "angle" else \
        {"min": 0.5, "max": 60.0, "precision": 2, "subtype": "DISTANCE", "unit": "LENGTH"}
    out["w_" + k] = FloatProperty(name=w.words, description=w.tip, **kw,
                                  **_over(lambda: float(_value(k)), lambda v: _set_value(k, v)))
    return out


def _side(key: str, words: str, where: str, least: float, most: float):
    return FloatProperty(name=words, min=least, max=most, precision=2, subtype="DISTANCE", unit="LENGTH",
                         description=f"Between the middles of the {where} walls. Pick Typed above to change it",
                         **_over(lambda: float(_value(key)), lambda v: _set_value(key, v)))


def _fields() -> dict:
    """Every field of the page; a wish of the generator has its own (Size > Typed holds the length and the width)."""
    out = {
        "size": EnumProperty(name="Size", items=SIZE_ITEMS,
                             description="How big the workshop is: small, medium or large for its kind, or typed",
                             **_over_items(SIZE_ITEMS, lambda: FORM["size"], _set_size)),
        "length": _side("length", "Length", "end", 2.0, 400.0),
        "width": _side("width", "Width", "long", 1.8, 120.0),
        "number": StringProperty(
            name="Number", maxlen=24,
            description="The workshop's number: the same number with the same kind, size and wishes gives the same "
                        "workshop on every PC. Type one and press Generate",
            **_over(lambda: number_now(bpy.context.scene), lambda v: FORM.update(text=v.strip() or None))),
        "crane_t": FloatProperty(
            name="Lifts", min=1.0, max=50.0, precision=1, description="How much the overhead crane lifts, in tonnes",
            **_over(_tonnes, lambda v: FORM["val"].update(crane=round(float(v), 1))))}
    for w in G.WISHES:
        if w.key not in ("length", "width"):
            out.update(_wish_field(w))
    return out


def _tonnes() -> float:
    v = FORM["val"].get("crane")
    return float(v) if G._is_num(v) else 5.0


FRMakerGenerate.__annotations__ = _fields()
UF.twins(FRMakerGenerate, "distance", None, "length", "width", *("w_" + w.key for w in G.WISHES
                                                             if w.what == "distance" and w.key not in ("length", "width")))
UF.twin(FRMakerGenerate, "w_pitch", "angle", "°")
UF.twin(FRMakerGenerate, "crane_t", "mass", "t")


def form(context=None) -> FRMakerGenerate:
    return (context or bpy.context).window_manager.fresing_maker_generate


# ---------------------------------------------------------------------------------------------------------- the buttons

def say(scene, text: str, bad: bool = False) -> None:
    SAID.update(text=" ".join(str(text).split()), bad=bool(bad), ws=MW.state(scene).workshop if text else "")


def said(scene) -> tuple:
    return (SAID["text"], SAID["bad"]) if SAID["text"] and SAID["ws"] == MW.state(scene).workshop else ("", False)


def _run(op, context, work, frame: bool = False) -> set:
    from . import machine_floor, maker_window
    scene = context.scene
    try:
        with machine_floor.film(scene) as film:
            line = work(scene)
        line = film.add(line)
    except ERRORS as exc:
        say(scene, str(exc), bad=True)
        op.report({"ERROR"}, SAID["text"])
        maker_window.redraw()
        return {"CANCELLED"}
    say(scene, line)
    op.report({"INFO"}, line)
    if frame and not outdoor(scene) and maker_window.window() is not None:
        maker_window.frame()
    maker_window.redraw()
    return {"FINISHED"}


def _ask(op, context, event, what: str, confirm: str) -> set:
    title, text = would_lose(context.scene, what)
    if text and not bpy.app.background:
        return context.window_manager.invoke_confirm(op, event, title=title, message=text, confirm_text=confirm,
                                                     icon="WARNING")
    return op.execute(context)


class FRESING_OT_ws_generate_page(bpy.types.Operator):
    """Generate a whole workshop: pick a kind and a size, and it stands round your machine – walls, roof, doors, windows,
    crane and looks. Again gives another one. The second press closes this page"""

    bl_idname = "fresing.ws_generate_page"
    bl_label = "Generate…"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        OPEN["on"] = not OPEN["on"]
        from . import maker_window
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_ws_generate_kind(bpy.types.Operator):
    """Picks this kind of workshop; press Generate to make it"""

    bl_idname = "fresing.ws_generate_kind"
    bl_label = "Kind of workshop"
    bl_options = {"INTERNAL"}

    kind: EnumProperty(name="Kind", items=KIND_ITEMS, default="machine", options={"SKIP_SAVE"},
                       description="Which kind of workshop")

    @classmethod
    def description(cls, context, properties):
        T = K.table()[properties.kind]
        a, b = (plan_size(properties.kind, s) for s in ("S", "L"))
        return (f"{T['words']}: {T['tip']} From about {MW._show(a[0], 'distance')} × {MW._show(a[1], 'distance')} to "
                f"{MW._show(b[0], 'distance')} × {MW._show(b[1], 'distance')}. Press Generate to make it")

    def execute(self, context):
        _fill(context.scene)
        pick_kind(self.kind)
        from . import maker_window
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_ws_generate_new(bpy.types.Operator):
    """Lets go of the picked building: Generate then puts a further hall beside the others instead of changing this one"""

    bl_idname = "fresing.ws_generate_new"
    bl_label = "Add another"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and target(context.scene) is not None

    def execute(self, context):
        MS.pick(context.scene, "")
        from . import maker_window
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_ws_generate(bpy.types.Operator):
    """Makes the workshop above: it stands round your machine, with its free floor under it. It takes the place of the one
    that is there – what you changed by hand is asked about first. Ctrl+Z takes it away again"""

    bl_idname = "fresing.ws_generate"
    bl_label = "Generate"
    bl_options = {"REGISTER", "UNDO"}

    def invoke(self, context, event):
        return _ask(self, context, event, "everything", "Replace")

    def execute(self, context):
        return _run(self, context, generate, frame=True)


WHAT = [("everything", "Again", "Another workshop of this kind and size: the next number, on the same place. What you hold "
                                "stays", 0),
        ("looks", "Only the looks", "Other walls, roof, floor and colours on this workshop; its shape and what stands in it "
                                    "stay", 1),
        ("things", "Only the things", "Other things inside this workshop – racks, benches, machines; the building stays", 2)]


class FRESING_OT_ws_generate_again(bpy.types.Operator):
    """Another workshop of this kind and size on the same place"""

    bl_idname = "fresing.ws_generate_again"
    bl_label = "Again"
    bl_options = {"REGISTER", "UNDO"}

    what: EnumProperty(name="What", items=WHAT, default="everything", options={"SKIP_SAVE"},
                       description="What is made anew")

    @classmethod
    def description(cls, context, properties):
        return next(w[2] for w in WHAT if w[0] == properties.what) + ". Your own changes are asked about first"

    @classmethod
    def poll(cls, context):
        if context.scene is None or hall(context.scene) is None:
            cls.poll_message_set("Press Generate first")
            return False
        return True

    def invoke(self, context, event):
        return _ask(self, context, event, self.what, "Replace")

    def execute(self, context):
        return _run(self, context, lambda scene: again(scene, self.what))


class FRESING_OT_ws_generate_back(bpy.types.Operator):
    """The workshop from before the last Generate or Again, on the same place. Your own changes are asked about first"""

    bl_idname = "fresing.ws_generate_back"
    bl_label = "Back"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and back_to(context.scene) is not None

    def invoke(self, context, event):
        got = back_to(context.scene)
        return _ask(self, context, event, got[0] if got else "everything", "Replace")

    def execute(self, context):
        return _run(self, context, back)


TEST = ("machine", "M", "217")                            # the workshop of the tour, the PC check and the guide


def set_up_test(scene) -> str:
    """The tour's / PC check's workshop: a machine shop, size M, number 217, round the model. Returns the page's line."""
    forget()
    scene.fresing.maker.tab, scene.fresing.maker.mode = "WORKSHOP", "SIMPLE"
    pick_kind(TEST[0])
    FORM["size"] = TEST[1]
    return generate(scene, TEST[2])


def check_test(scene) -> str:
    """The test workshop in numbers; raises when it is not the one its number stands for, or not round the model."""
    h = hall(scene)
    if h is None:
        raise RuntimeError("there is no generated workshop in the project")
    if (h.rec["kind"], G.number_text(h.rec)) != (TEST[0], TEST[2]):
        raise RuntimeError(f"it is a {h.rec['kind']} with number {G.number_text(h.rec)}, not {TEST[0]} {TEST[2]}")
    ws, b = MW.get(scene), target(scene)
    if not MS.machines_in(scene, b):
        raise RuntimeError("the model does not stand inside the workshop")
    groups, words = H.changed(H.pull(ws, h)[0])
    if groups:
        raise RuntimeError("the workshop is not as its number makes it: " + H.listed(words))
    stops = [p.text for p in MW.checked(scene) if p.stops]
    if stops:
        raise RuntimeError("the workshop has a fault: " + stops[0])
    xs, ys = [p[0] for q in b.polys for p in q], [p[1] for q in b.polys for p in q]
    return (f"machine shop, number 217: {max(xs) - min(xs):.1f} x {max(ys) - min(ys):.1f} m, "
            f"{plural(len(b.rooms), 'room')}, {plural(len(ws.openings), 'door and window', 'doors and windows')}, "
            f"{plural(len(ws.cranes), 'crane')}")


def _on_load(*_args) -> None:
    forget()
    OPEN["on"] = False


_on_load = bpy.app.handlers.persistent(_on_load)


def register_props() -> None:
    bpy.types.WindowManager.fresing_maker_generate = bpy.props.PointerProperty(type=FRMakerGenerate)
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)


def unregister_props() -> None:
    while _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    if hasattr(bpy.types.WindowManager, "fresing_maker_generate"):
        del bpy.types.WindowManager.fresing_maker_generate


CLASSES = (FRMakerGenerate, FRESING_OT_ws_generate_page, FRESING_OT_ws_generate_kind, FRESING_OT_ws_generate_new,
           FRESING_OT_ws_generate, FRESING_OT_ws_generate_again, FRESING_OT_ws_generate_back)
