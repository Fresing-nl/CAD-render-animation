"""Vehicles in the app (task 0836g): the page where one is chosen, the window for many, and the buttons of ``ui_vehicles.py``.

The page is a function window (``form_window``). What is chosen on it lives in ``PAGE`` (``core/vehicles/page.Page``), not in the project: only
Place – then a click in the view, ``vehicle_hold.py`` – and Change alter the scene, each as one undo step. The page draws a vehicle's choices by
their sort and knows no type by name (``tasks/0836/PAGE.md`` for who adds to it)."""
from __future__ import annotations

import os
import random
import time

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, FloatVectorProperty, IntProperty, StringProperty

from ..core import ral
from ..core import vehicles as core
from ..core.vehicles import combination as C, many as M, page as PG, paint, spec as SP, train_uses as TU
from ..core.words import plural
from . import vehicle_ahead, vehicle_pictures as VP, vehicle_sets as S, vehicles as B
from .ops_parts import _quiet_scene, wait_cursor

PAGE: dict = {"page": None, "many": ""}
NUMBERS: dict = {}                       # window-manager property -> what it was declared with


def page() -> PG.Page | None:
    return PAGE["page"]


def _new_seed() -> int:
    return random.SystemRandom().randrange(1, 2 ** 31)


class _Base:
    """Greyed with the reason in the Client view (there one only looks)."""

    @classmethod
    def poll(cls, context):
        why = _quiet_scene(context)
        if why:
            cls.poll_message_set(why)
        return not why


class _Page(_Base):
    """The page's own buttons: nothing in the project changes, so no undo step."""
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return page() is not None and not _quiet_scene(context)

    def done(self) -> set:
        ready()
        return {"FINISHED"}


def ready() -> None:
    """After every choice: the numbers' sliders, the picture, the windows drawn again."""
    p = page()
    if p is None:
        return
    declare_numbers(p.sp)
    if not bpy.app.background:
        VP.letters()
        pt = p.sp.get("paint") or {}
        for q in p.row:                                                  # (each one's own logo)
            if (q.get("paint") or {}).get("kit"):
                VP.logo(q["paint"]["kit"], paint.name_colour(q))
        for k in {pt.get("kit"), *([k.name for k in kits()] if (PAGE.get("show") or {}).get("what") == "logo" else ())} - {None, ""}:
            VP.logo(k, paint.name_colour(p.sp))
        VP.ask(p.seen(), live=True)
        VP.warm(p.whole)
        from . import vehicle_hold
        vehicle_hold.follow_page(p)
    from . import ops_setup
    ops_setup.redraw_all()


def next_one() -> None:
    """Keep open (task 0927): the vehicle after the one that was put down – the same, or with the page's tick another one at random."""
    p = page()
    if p is None or p.change or not bpy.context.window_manager.fr_v_next_random:
        return
    try:
        p.random(_new_seed())
    except ValueError as exc:
        p.said = [str(exc)]
    ready()


# ---------------------------------------------------------------------------
# numbers as sliders: one window-manager property per number the vehicle has
# ---------------------------------------------------------------------------

def prop_of(path: str) -> str:
    return "fr_vn_" + path.replace(".", "__")


def _declare(path: str, f) -> None:
    name = prop_of(path)
    if f.sort == "text":
        return _declare_text(name, path, f)
    sign = (f.lo, f.hi, f.step, f.unit, f.label)
    if NUMBERS.get(name) == sign:
        return

    def get(_self):
        p = page()
        try:
            v = p.sub_value(path)[0] if "." in path else SP.value(p.sp, path)
        except (AttributeError, IndexError, StopIteration, TypeError, ValueError):
            v = None
        return float(f.lo if v is None else v)

    def put(_self, v):
        if page() is not None and abs(get(None) - f.on_step(v)) > 1e-6:
            page().choose(path, v)
            ready()
    n = 0 if f.step >= 1 else 1 if f.step >= .1 else 2
    setattr(bpy.types.WindowManager, name, FloatProperty(
        name=f.label, description=f"{f.label}, from {PG.number(f, f.lo)} to {PG.number(f, f.hi)}. What no longer fits beside it gives way, and the "
                                  "line under the picture says so", min=f.lo, max=f.hi, step=max(1, int(f.step * 100)), precision=n, get=get, set=put))
    NUMBERS[name] = sign


def _declare_text(name: str, path: str, f) -> None:
    sign = ("text", f.most, f.label, f.blank)
    if NUMBERS.get(name) == sign:
        return

    def get(_self):
        p = page()
        try:
            v = p.sub_value(path)[0] if "." in path else SP.value(p.sp, path)
        except (AttributeError, IndexError, StopIteration, TypeError, ValueError):
            v = None
        return v if isinstance(v, str) else ""

    def put(_self, v):
        if page() is not None and (f.tidy(v) or "") != get(None):
            page().choose(path, v)
            ready()
    setattr(bpy.types.WindowManager, name, StringProperty(
        name=f.label, description=f"{f.label}: {f.range()}. It is written on the vehicle at once; an empty field " + (
            "leaves its place empty, Auto brings back what stood there" if f.blank else "leaves it as it comes"), maxlen=80, get=get, set=put))
    NUMBERS[name] = sign


def declare_numbers(sp: dict) -> None:
    for f in core.fields(sp):
        if f.sort in ("number", "text"):
            _declare(f.id, f)
        elif f.sort == "several":
            for i, (_id, _own, o) in enumerate(PG.entries(sp, f.id)):
                for g in o.fields if o is not None else ():
                    if g.sort in ("number", "text"):
                        _declare(f"{f.id}.{i}.{g.id}", g)


def _dirt_get(_self):
    return 100.0 * float(page().sp.get("dirt", .25)) if page() else 0.0


def _dirt_set(_self, v):
    if page() is not None:
        page().choose("dirt", round(v / 100.0, 2))
        ready()


COLOURS = {"c1": "Colour 1", "c2": "Colour 2", "c3": "Colour 3", "vessel": "Its colour", "second": "Its second colour", "works": "The working part's colour"}


def _name_get(_self):
    return str((page().sp.get("paint") or {}).get("kit") or "") if page() is not None else ""


def _name_set(_self, t):
    if page() is not None:
        page().logo(t.strip()[:40])
        ready()


def _colour(which: str):
    def get(_self):
        p = page()
        pt = (p.sp.get("paint") or {}) if p else {}
        c = pt.get(which)
        if p and not c and which in ("vessel", "second", "works"):           # not chosen: what it shows then
            n = paint.numbers(p.sp)
            return tuple(v - 1 for v in n["cs"]) if which == "second" and paint.given(n["cs"]) else n["b"]
        return paint.linear(PG.shown_colour(pt, which) if which in ("c1", "c2", "c3") else c or "RAL 7037")

    def put(_self, v):
        from .materials import _srgb_hex
        if page() is not None:
            page().colour(which, _srgb_hex(v))
            ready()

    def text(_self):
        p = page()
        return str((p.sp.get("paint") or {}).get(which) or "") if p else ""

    def typed(_self, t):
        if page() is None or not t.strip():
            if page() is not None and which not in ("c1", "c2", "c3"):
                page().set_paint(**{which: None})                        # (a part's own colour: empty = as usual)
                ready()
            return
        got = PG.colour_of(t)
        if got:
            page().colour(which, got)
        else:
            page().said = [PG.NO_COLOUR.format(t)]
        ready()
    return get, put, text, typed


# ---------------------------------------------------------------------------
# the page
# ---------------------------------------------------------------------------

def selected(context) -> list:
    """The vehicles that are selected, each once."""
    out = []
    for ob in getattr(context, "selected_objects", None) or ():
        r = B.of(ob)
        if r is not None and r not in out:
            out.append(r)
    act = getattr(context, "active_object", None)
    r = B.of(act) if act is not None else None
    if r in out:
        out.insert(0, out.pop(out.index(r)))
    return out


def open_page(roots=(), group: str = "") -> PG.Page:
    """Start the page: for a new vehicle, or for those that are to be changed."""
    from . import ops_truck_page
    ops_truck_page.look_up()
    PAGE["show"] = None
    TOLD.clear()
    if roots:
        from . import vehicle_trains as VT
        sp = B.spec(roots[0])
        if SP.design_of(sp) is None:
            raise ValueError(SP.problems(sp)[0])
        whole, at, names = VT.read(roots[0].users_scene[0] if roots[0].users_scene else bpy.context.scene, roots[0])
        if all(r.name in names for r in roots):                          # one vehicle, or a truck with what is coupled behind it
            PAGE["page"] = PG.Page(whole, names[:1], at)
            PAGE["placed"] = names
        else:
            PAGE["page"], PAGE["placed"] = PG.Page(sp, [r.name for r in roots]), []
    else:
        there = PG.types()
        if not there:
            raise ValueError("There are no vehicles to choose yet")
        old = page()
        if old is not None and not old.change and not group and SP.design_of(old.whole) is not None:
            old.said = []                                                # the last one again: a second like it is two clicks
        else:
            PAGE["page"] = PG.Page(PG.first(group if group in there else there[0]))
    ready()
    return PAGE["page"]


class FRESING_OT_veh_page(_Base, bpy.types.Operator):
    """Choose a vehicle: first its type, then the design you like from the pictures, then everything on it, from pictures. Random
    makes one for you. Save as mine… keeps it for every project. Then click in the 3D view where it goes"""
    bl_idname = "fresing.veh_page"
    bl_label = "Add vehicle…"
    bl_options = set()                                                   # the click that puts it down, and Change, are the undo steps
    fr_form = "window"

    change: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"}, description="Change the selected vehicles")
    group: StringProperty(default="", options={"SKIP_SAVE", "HIDDEN"}, description="The type to start with")
    each: BoolProperty(name="Each its own, at random", default=False, options={"SKIP_SAVE"},
                       description="Every selected vehicle becomes another one at random; what is locked on this page is the same for all of them")

    @classmethod
    def description(cls, context, properties):
        return ("Opens the page with this vehicle's choices. It keeps its place, its direction and its lamps; with several selected, only what you "
                "choose here changes on each of them") if properties.change else " ".join(cls.__doc__.split())

    def invoke(self, context, event):
        from . import form_window
        roots = selected(context) if self.change else []
        if self.change and not roots:
            self.report({"INFO"}, "Click a vehicle in the 3D view first")
            return {"CANCELLED"}
        try:
            open_page(roots, self.group)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        n = len(page().change) if roots else 0
        return form_window.open(self, context, width=1240, height=1000, min_width=560, icon="AUTO",
                                title=f"Change {plural(n, 'vehicle')}" if n > 1 else "Change this vehicle" if n else "Add vehicle",
                                confirm=(f"Change {plural(n, 'vehicle')}" if n > 1 else "Change") if n else "Place it: click where it goes")

    @classmethod
    def fr_stays(cls) -> bool:
        """Its window stays after "Place it" (task 0927)."""
        from . import keep_open
        p = page()
        return p is not None and not p.change and keep_open.on()

    def draw(self, context):
        from . import ui_vehicles
        ui_vehicles.draw_page(self, context)

    def execute(self, context):
        p = page()
        if p is None:
            self.report({"WARNING"}, "Open the page first: Add vehicle…")
            return {"CANCELLED"}
        bad = SP.problems(p.whole)
        if bad:
            self.report({"ERROR"}, bad[0])
            return {"CANCELLED"}
        if not p.change:
            from . import keep_open, vehicle_hold
            if not keep_open.start("fresing.veh_place"):
                vehicle_hold.start_soon("fresing.veh_place")
            return {"FINISHED"}
        roots = [r for r in (context.scene.objects.get(n) for n in p.change) if r is not None and B.is_vehicle(r)]
        if not roots:
            self.report({"WARNING"}, "The vehicles are not there any more")
            return {"CANCELLED"}
        placed = [n for n in PAGE.get("placed") or p.change if n in context.scene.objects]
        if len(p.change) == 1 and (len(p.row) > 1 or len(placed) > 1):
            return _train_changed(self, context, placed, dict(p.whole))
        jobs, words = [], []
        for i, r in enumerate(roots):
            try:
                jobs.append((r, _another(p.sp, p.locks, True) if self.each and len(roots) > 1 else p.for_vehicle(B.spec(r))))
            except ValueError as exc:
                words.append(f"{r.name}: {exc}")
        if self.each and words and p.mine == "ONLY":
            self.report({"WARNING"}, words[0])
            return {"CANCELLED"}
        return _changed(self, context, jobs, words, change_lamps="state" in p.touched and p.give in ("", PG.ALL))


TOLD: dict = {}                          # what was said to be lost -> when


def _not_told(lines: list) -> list:
    """``lines`` when the user has not just read them, else []."""
    now, last = time.monotonic(), TOLD.get(tuple(lines))
    TOLD.clear()
    if not lines or last is not None and now - last < 120:
        return []
    TOLD[tuple(lines)] = now
    return lines


def _targets(op, context, ids):
    """Blender session IDs survive undo and renaming. Never keep an RNA wrapper across the wait."""
    why = _quiet_scene(context)
    if not why:
        found = {r.session_uid: r for r in B.vehicles(context.scene)}
        if all(uid in found for uid in ids):
            return [found[uid] for uid in ids]
    op.report({"WARNING"}, why or "A vehicle is gone. Nothing changed")
    return None


def _changed(op, context, jobs, words, after=None, *, change_lamps=False) -> set:
    """``after(context)``: what else belongs to it, in the same undo step, once they are changed."""
    ids = [r.session_uid for r, _ in jobs]
    specs = [sp for _, sp in jobs]

    def now(op, context) -> set:
        roots = _targets(op, context, ids)
        if roots is None:
            return {"CANCELLED"}
        jobs = list(zip(roots, specs))
        with wait_cursor(context):
            gone = _not_told(B.lost(jobs))
            if gone:                                                     # said before, not after: the second press does it
                line = f"{gone[0]}{f' (and {len(gone) - 1} more)' if len(gone) > 1 else ''}. Nothing is changed yet: press it again to go on"
                if page() is not None and page().change:
                    page().said = [line]
                op.report({"WARNING"}, line)
                return {"CANCELLED"}
            n, more = S.change_all(context.scene, jobs, change_lamps=change_lamps)
        said = words + more
        if not n:
            op.report({"WARNING"}, said[0] if said else "Nothing changed")
            return {"CANCELLED"}
        if after is not None:
            after(context)
        from .ops_panels import undo_step
        undo_step("Change vehicle")
        op.report({"WARNING"} if said else {"INFO"}, f"{plural(n, 'vehicle')} changed" + (f". {said[0]}" if said else ""))
        return {"FINISHED"}

    return vehicle_ahead.when_ready(op, context, specs, now, plural(len(ids), "vehicle"))


def _train_changed(op, context, names: list, whole: dict) -> set:
    """A placed truck with its trailers becomes the one on the page (also: a truck gets one, or loses it)."""
    from . import vehicle_trains as VT

    ids = [context.scene.objects[n].session_uid for n in names]

    def now(op, context) -> set:
        scene = context.scene
        roots = _targets(op, context, ids)
        if roots is None:
            return {"CANCELLED"}
        names = [r.name for r in roots]
        why = VT.why_not(scene, names, whole)
        gone = [] if why else _not_told(VT.lost(scene, names, whole))
        if why or gone:
            line = why or f"{gone[0]}{f' (and {len(gone) - 1} more)' if len(gone) > 1 else ''}. Nothing is changed yet: press it again to go on"
            if page() is not None and page().change:
                page().said = [line]
            op.report({"WARNING"}, line)
            return {"CANCELLED"}
        with wait_cursor(context):
            n, said = VT.change(scene, names, whole)
        from .ops_panels import undo_step
        undo_step("Change vehicle")
        op.report({"WARNING"} if said else {"INFO"}, f"{plural(n, 'vehicle')} changed" + (f". {said[0]}" if said else ""))
        return {"FINISHED"}
    return vehicle_ahead.when_ready(op, context, [q for q, _dx in C.apart(whole)], now, plural(len(C.row(whole)), "vehicle"), parts=not C.TR.is_rail(whole))


class FRESING_OT_veh_pick(_Page, bpy.types.Operator):
    """Pick this one"""
    bl_idname = "fresing.veh_pick"
    bl_label = "Pick"

    group: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    design: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        if properties.group:
            g = SP.GROUPS.get(properties.group, "")
            return f"Shows a picture of every design of {g.lower()}" if properties.group in PG.types() else f"{g}: there are none to choose yet"
        if page() is not None and page().train:
            got = next((q for q in C.TR.picks() if q[0] == properties.design), None)
            return f"{got[1]}. It takes the place of the line that is chosen; {got[2][:1].lower() + got[2][1:]}" if got else cls.__doc__
        d = SP.design(properties.design)
        return f"{d.title}. {d.about or 'Then set its colour and what is on it below'}" if d else cls.__doc__

    def execute(self, context):
        page().pick_group(self.group) if self.group else page().pick_design(self.design)
        return self.done()


class FRESING_OT_veh_set(_Page, bpy.types.Operator):
    """Choose this"""
    bl_idname = "fresing.veh_set"
    bl_label = "Choose"

    path: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    value: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    act: EnumProperty(items=[("SET", "Set", ""), ("AUTO", "Automatic", ""), ("ADD", "Add", ""), ("TAKE", "Take off", "")], options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        p, name = page(), properties.path.split(".")[0]
        if properties.act == "AUTO":
            return "Back to automatic: the app works it out from the other choices"
        if properties.act == "TAKE":
            return "Takes this off the vehicle"
        f = SP.field_of(p.sp, name) if p is not None else None
        if f is None or "." in properties.path:
            return cls.__doc__
        why = p.why_not(name, properties.value)
        what = PG.label(f, properties.value)
        if why:
            return f"{what} does not fit now: {why}. Pick it anyway and the other choice gives way where it can"
        return f"Puts this on the vehicle: {what.lower()}" if properties.act == "ADD" else f"{f.label}: {what.lower()}"

    def execute(self, context):
        p = page()
        if self.act == "ADD":
            p.add(self.path, self.value)
        elif self.act == "TAKE":
            name, i = self.path.split(".")
            p.take(name, int(i))
        else:
            p.choose(self.path, None if self.act == "AUTO" else self.value)
        return self.done()


class FRESING_OT_veh_lock(_Page, bpy.types.Operator):
    """Locked: Random leaves this as it is. Click to lock or unlock"""
    bl_idname = "fresing.veh_lock"
    bl_label = "Lock"

    name: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        page().lock(self.name)
        return self.done()


class FRESING_OT_veh_random(_Page, bpy.types.Operator):
    """Another vehicle at random, as often as you like. What you locked (the small locks beside the choices) stays"""
    bl_idname = "fresing.veh_random"
    bl_label = "Random"

    heading: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    all: BoolProperty(options={"SKIP_SAVE", "HIDDEN"})
    at: IntProperty(default=-1, options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        if properties.all:
            return "Another truck and another trailer at random that fit each other. What you locked stays, and so does a whole vehicle with a lock beside its name"
        if properties.at >= 0:
            return "Another one at random in this place that fits the others. What you locked on it stays"
        return f"Other {properties.heading.lower()} at random, as often as you like; everything else stays" if properties.heading else " ".join(cls.__doc__.split())

    def execute(self, context):
        from . import ops_truck_page
        p, was = page(), page().at
        try:
            p.at = min(self.at, len(p.row) - 1) if self.at >= 0 else was
            page().random(_new_seed(), self.heading, ops_truck_page.specs(), self.all)
        except ValueError as exc:
            page().said = [str(exc)]
        p.at = min(was, len(p.row) - 1)
        return self.done()


class FRESING_OT_veh_paint(_Page, bpy.types.Operator):
    """How it is painted: which parts have which colour. The colours are below"""
    bl_idname = "fresing.veh_paint"
    bl_label = "Paint"

    scheme: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    which: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    colour: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    kit: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    ready: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    logo: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    where: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        if properties.colour:
            return f"Paints it in {properties.colour}"
        if properties.ready:
            return "Paints cab, frame and body in these colours together. Every colour can be changed after that"
        if properties.logo:
            return "Takes the logo and the name off" if properties.logo == NO_LOGO else "Puts this brand kit's logo on. The paint stays as it is"
        if properties.where:
            return "Puts the logo or the name here too, or takes it off here"
        if properties.kit:
            return "Paints it in this brand kit's two colours, with its logo on both sides"
        return f"{paint.SCHEMES[properties.scheme][0]}. The colours are below" if properties.scheme in paint.SCHEMES else cls.__doc__

    def execute(self, context):
        p = page()
        if self.kit:
            k = next((k for k in kits() if k.name == self.kit), None)
            if k is not None:
                stay = {n: v for n, v in p.sp["paint"].items() if n not in ("scheme", "c1", "c2", "c3", "name")}
                p.paint({**stay, "scheme": "company", "c1": PG.colour_of(k.color1) or "RAL 9016", "c2": PG.colour_of(k.color2) or "RAL 5010", "kit": k.name})
        elif self.ready:
            p.take_ready(self.ready)
        elif self.logo:
            p.logo("" if self.logo == NO_LOGO else self.logo)
        elif self.where:
            p.logo_on(self.where)
        elif self.colour:
            p.colour(self.which or "c1", self.colour)
        elif self.scheme in paint.SCHEMES:
            p.scheme(self.scheme)
        return self.done()


NO_LOGO = "-"


def kits() -> list:
    from ..core import brand
    from . import locations
    return [k for f in locations.paths("brand_kits") for k in brand.list_kits(f)]


# ---------------------------------------------------------------------------
# menus of the page
# ---------------------------------------------------------------------------

class FRESING_MT_veh_colours(bpy.types.Menu):
    bl_label = "Colours"
    bl_description = "Colours that are often seen on this type of vehicle"

    def draw(self, context):
        p, which = page(), getattr(context, "fr_vpath", "c1")
        if p is None:
            return
        seen = dict.fromkeys([*paint.ROAD.get(p.group, paint.ROAD["van"]), *paint.CONTRACTOR, *paint.SECOND])
        for c in seen:
            op = self.layout.operator("fresing.veh_paint", text=f"{c}  {ral.lookup(c)[1]}")
            op.which, op.colour = which, c


class FRESING_MT_veh_kits(bpy.types.Menu):
    bl_label = "Brand kits"
    bl_description = "Your brand kits: the vehicle gets their two colours and the logo"

    def draw(self, context):
        got = kits()
        for k in got:
            self.layout.operator("fresing.veh_paint", text=k.name).kit = k.name
        if not got:
            self.layout.label(text="No brand kit yet: make one in 6 Animation > Product video")


class FRESING_MT_veh_ready(bpy.types.Menu):
    bl_label = "Ready paints"
    bl_description = "Colours for cab, frame and body that go together"

    def draw(self, context):
        p = page()
        for r in p.ready() if p is not None else ():
            self.layout.operator("fresing.veh_paint", text=r.label).ready = r.id


class FRESING_MT_veh_logos(bpy.types.Menu):
    bl_label = "Logo"
    bl_description = "The logo of one of your brand kits on this vehicle, in any paint"

    def draw(self, context):
        self.layout.operator("fresing.veh_paint", text="None").logo = NO_LOGO
        got = kits()
        for k in got:
            self.layout.operator("fresing.veh_paint", text=k.name).logo = k.name
        if not got:
            self.layout.label(text="No brand kit yet: make one in 6 Animation > Product video")


class FRESING_MT_veh_lamps(bpy.types.Menu):
    bl_label = "Lamps"
    bl_description = "How the lamps of the selected vehicles are"

    def draw(self, context):
        for s in SP.STATES:
            self.layout.operator("fresing.veh_state", text=state_words(s)[0]).state = s


def state_words(s: str) -> tuple:
    from ..core import lamps
    return lamps.STATES[s][:2]


# ---------------------------------------------------------------------------
# buttons on what is selected
# ---------------------------------------------------------------------------

class _Selected(_Base):
    bl_options = {"UNDO"}

    @classmethod
    def poll(cls, context):
        why = _quiet_scene(context) or ("" if selected(context) else "Click a vehicle in the 3D view first")
        if why:
            cls.poll_message_set(why)
        return not why


def _another(sp: dict, locks, several: bool) -> dict:
    """One at random in its place; of several, vans take the few bodies that ``many`` has (each new one takes a while)."""
    seed, p = _new_seed(), page()
    if p is not None and (p.mine == "ONLY" or p.mine == "HALF" and seed % 2):
        from . import ops_truck_page
        new = PG.another_of(ops_truck_page.specs(), sp, seed, locks)
        if new is not None:
            return {**C.alone(new), "state": sp.get("state", "AUTO")}
        if p.mine == "ONLY":
            raise ValueError("No saved vehicle fits these locks. Unlock a choice or use Save as mine…")
    if C.TR.is_rail(sp):                                                 # (the same kind of vehicle in another look)
        from ..core.vehicles import train_uses
        dressed = train_uses.dress([{"v": C.TR.bare(sp), "turned": False, "set": 0}], seed)[0]["v"]
        return {**PG._kept(dressed, sp, locks), "state": sp.get("state", "AUTO")}
    new = PG.another(sp, seed, locks, *((p.use, p.place) if p is not None and p.group == SP.get(sp["kind"]).group else ()))
    new = C.alone(new)                                                   # (what stands there stays one vehicle)
    return M.few(new, seed) if several and set(locks) <= {"group", "design"} else new


class FRESING_OT_veh_another(_Selected, bpy.types.Operator):
    """Another vehicle of the same type at random in the place of each selected one. What is locked on the page (Change…) stays; place,
    direction and lamps too"""
    bl_idname = "fresing.veh_another"
    bl_label = "Another at random"
    bl_options = set()

    def execute(self, context):
        locks = page().locks if page() is not None else {"group"}
        jobs, words = [], []
        rows = selected(context)
        from . import vehicle_rail as VR
        if rows and VR.mark(rows[0]) is not None:                        # a train: another whole one
            whole, _at, names = VR.read(context.scene, rows[0])
            if len(names) > 1:
                from ..core.vehicles import train_uses
                p = page()
                return _train_changed(self, context, names, train_uses.random_train(_new_seed(), p.use if p is not None and p.train and train_uses.use(p.use) else ""))
        for r in rows:
            sp = B.spec(r)
            if SP.design_of(sp) is None:
                words.append(f"{r.name}: {SP.problems(sp)[0]}")
                continue
            try:
                jobs.append((r, _another(sp, locks, len(rows) > 1)))
            except ValueError as exc:
                self.report({"WARNING"}, str(exc))
                return {"CANCELLED"}
        return _changed(self, context, jobs, words)


class FRESING_OT_veh_newest(_Selected, bpy.types.Operator):
    """Makes the selected vehicles anew in the newest shape of their design. The app never does this by itself: vehicles in a project stay as
    they were made"""
    bl_idname = "fresing.veh_newest"
    bl_label = "Newest shape"
    bl_options = set()

    def execute(self, context):
        jobs = [(r, {**sp, "made": SP.version_now(sp)}) for r in selected(context) for sp in (B.spec(r),) if SP.design_of(sp) is not None and is_old(sp)]
        if not jobs:
            self.report({"INFO"}, "They have the newest shape already")
            return {"CANCELLED"}
        return _changed(self, context, jobs, [])


def is_old(sp: dict) -> bool:
    return SP.design_of(sp) is not None and sp.get("made") != SP.version_now(sp)


class FRESING_OT_veh_state(_Selected, bpy.types.Operator):
    """Sets the lamps of the selected vehicles"""
    bl_idname = "fresing.veh_state"
    bl_label = "Lamps"

    state: StringProperty(default="AUTO", options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        return f"{state_words(properties.state)[0]}: {state_words(properties.state)[1]}" if properties.state in SP.STATES else cls.__doc__

    def execute(self, context):
        if self.state not in SP.STATES:
            return {"CANCELLED"}
        S.set_state(context.scene, selected(context), self.state)
        return {"FINISHED"}


class FRESING_OT_veh_remove(_Selected, bpy.types.Operator):
    """Takes the selected vehicles out of the project"""
    bl_idname = "fresing.veh_remove"
    bl_label = "Remove"

    def execute(self, context):
        stays = [r.name for r in selected(context) if S.on_axles(r)]
        n = remove_selected(context)
        said = f"'{stays[0]}' is on its axles, with its joints: press Delete in the view to remove it" if stays else ""
        if not n:
            self.report({"WARNING"}, said or "Nothing removed")
            return {"CANCELLED"}
        self.report({"WARNING"} if said else {"INFO"}, f"{plural(n, 'vehicle')} removed" + (f". {said}" if said else ""))
        return {"FINISHED"}


def remove_selected(context) -> int:
    roots = [r for r in selected(context) if not S.on_axles(r)]           # (those go by the app's Remove window, joints and all)
    from . import transporter
    driving = [(r, transporter.of(context.scene, r)) for r in roots]
    for r, item in driving:
        if item is not None:
            transporter.remove(context.scene, transporter.of(context.scene, r))      # (with its row in the list, its drives and its table)
    B.remove(context.scene, *[r for r, item in driving if item is None])
    return len(roots)


class FRESING_OT_veh_swap_quay(_Base, bpy.types.Operator):
    """Changes the plain vans, pick-ups and flat-beds of the real quay into vehicles of the app, on the same places, each its own. After that
    you can click, change and remove each one"""
    bl_idname = "fresing.veh_swap_quay"
    bl_label = "Change the quay's plain vehicles"
    bl_options = set()                                                   # its undo step comes when they stand there

    def execute(self, context):
        seed = _new_seed()
        specs = [sp for _p, sp in S.quay_draws(context.scene, seed) if sp is not None] if S.quay_has_cars(context.scene) else []
        return vehicle_ahead.when_ready(self, context, specs, lambda o, c: self.swap(o, c, seed), plural(len(specs), "vehicle"))

    @staticmethod
    def swap(op, context, seed: int) -> set:
        try:
            with wait_cursor(context):
                n, words = S.swap_quay(context.scene, seed)
        except ValueError as exc:
            op.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        from .ops_panels import undo_step
        undo_step("Change the quay's vehicles")
        op.report({"INFO"}, f"{plural(n, 'vehicle')} on the quay changed" + (f". {words[0]}" if words else ""))
        return {"FINISHED"}


# ---------------------------------------------------------------------------
# many at once
# ---------------------------------------------------------------------------

_KEEP: dict = {}                          # Blender does not keep the texts of a list worked out at each draw


def _road_items(_self, context):
    rows = [("", "All roads", "Vehicles on every road of the terrain")] + [(r.id, r.id, f"Only on '{r.id}'") for r in S.roads(context.scene)]
    _KEEP["roads"] = [(a or "ALL", b, c) for a, b, c in rows]
    return _KEEP["roads"]


def _way_items(_self, _context):
    return [("ROAD", "Along a road", "On the lanes of the terrain's roads, driving the right way; heavy vehicles keep to the outer lane"),
            ("QUEUE", "Queue at a gate", "Nose to tail, back from the place you click; on a road the queue follows its lane"),
            ("BAYS", "In parking bays", "Beside a line you draw with two clicks; lamps off"),
            ("QUAY", "On the quay", "Parked along the back of the real quay; lamps off"),
            ("YARD", "Wagons in rows", "Railway wagons standing coupled in rows beside each other, along a line you draw with two clicks"),
            ("TRACKS", "Wagons on the tracks", "Railway wagons left on the yard, port and factory tracks of this project")]


class FRESING_OT_veh_many(_Base, bpy.types.Operator):
    """Puts many vehicles in the scene at once: along a road, as a queue at a gate, in parking bays, on the quay, or wagons in a yard. Each one is its own: click it
    later to change, move or remove it"""
    bl_idname = "fresing.veh_many"
    bl_label = "Many at once…"
    bl_options = set()                                                   # its undo step comes when they stand there
    fr_form = "window"

    sid: StringProperty(default="", options={"SKIP_SAVE", "HIDDEN"}, description="The set whose settings change")
    way: EnumProperty(name="Where", items=[(a, b, c, i) for i, (a, b, c) in enumerate(_way_items(None, None))], default="ROAD",
                      description="Where the vehicles stand or drive")
    road: EnumProperty(name="Road", items=_road_items, description="Which road they drive on")
    gap: FloatProperty(name="Distance between them", default=40.0, min=2.0, max=300.0, subtype="DISTANCE", unit="LENGTH",
                       description="From the tail of one to the nose of the next, on average. 15 m is dense town traffic, 40 m a busy road, 150 m a quiet one; "
                                   "under 4 m they stand still")
    number: IntProperty(name="Number", default=10, min=1, max=M.MOST, description="How many vehicles stand in the queue")
    filled: FloatProperty(name="Bays taken", default=80.0, min=1.0, max=100.0, subtype="PERCENTAGE", description="How many of the bays have a vehicle in them")
    bay: FloatProperty(name="Bay width", default=3.5, min=2.2, max=6.0, subtype="DISTANCE", unit="LENGTH",
                       description="How wide one parking bay is. A truck needs about 3.5 m, a car 2.5 m; wider vehicles stay out")
    deep: FloatProperty(name="Bay length", default=18.0, min=4.0, max=30.0, subtype="DISTANCE", unit="LENGTH",
                        description="How long one parking bay is: 18 m for a truck with its trailer, 5 m for a car")
    angle: FloatProperty(name="Angle", default=90.0, min=0.0, max=90.0, step=1500,
                         description="Degrees between the line and the bays: 90 = square to it, 45 = slanting, 0 = one behind the other along it")
    other_side: BoolProperty(name="On the other side of the line", default=False, description="The bays lie on the right of the line instead of on its left")
    only: EnumProperty(name="Types", options={"ENUM_FLAG"}, items=[(g, t, f"{t} may be among them", "NONE", 1 << i) for i, (g, t) in enumerate(SP.GROUPS.items())],
                       default={"van", "truck", "car"}, description="Which types of vehicles are among them")
    tracks: IntProperty(name="Rows", default=4, min=1, max=60, description="How many rows of wagons lie beside each other")
    apart: FloatProperty(name="From row to row", default=4.5, min=3.6, max=20.0, subtype="DISTANCE", unit="LENGTH",
                         description="From the middle of one row to the middle of the next. Tracks of a yard lie about 4.5 m apart")
    wagons: EnumProperty(name="Wagons", items=[(k, v[0], f"{v[0]} stand there, in short cuts") for k, v in TU.CUTS.items()], default="goods", description="Which wagons stand there")
    paint: EnumProperty(name="Colours", items=[("ANY", "As on the road", "Colours as they are seen on the road, mostly white"),
                                               ("WHITE", "All white", "Every vehicle is plain white"),
                                               ("ONE", "One colour", "Every vehicle has the same colour"),
                                               ("KIT", "One company", "Your brand kit's colours and logo on every vehicle")],
                        description="The colours of the vehicles")
    colour: StringProperty(name="Colour", default="RAL 5010", description="A RAL number, such as 5010, or #1A2B3C")
    kit: StringProperty(name="Brand kit", default="", description="The name of your brand kit")
    seed: IntProperty(name="Number of the draw", default=1, min=1, max=2 ** 31 - 1,
                      description="The same number gives the same vehicles on the same places. Shuffle takes the next one")

    def invoke(self, context, event):
        from . import form_window
        a = S.wishes(context.scene, self.sid) if self.sid else None
        if a is not None:
            self.way, self.gap, self.number, self.filled, self.bay = a["way"], a["gap"], a["number"], 100 * a["filled"], a["bay"]
            self.deep, self.angle, self.other_side, self.seed = a["deep"], a["angle"], a["other_side"], a["seed"]
            self.only = set(a["only"])
            self.tracks, self.apart, self.wagons = a["tracks"], a["apart"], a["wagons"]
            self.paint = "KIT" if a["kit"] else "ONE" if a["colour"] else "WHITE" if a["scheme"] == "white" else "ANY"
            self.colour = a["colour"] or self.colour
            self.kit = a["kit"][0] if a["kit"] else self.kit
            try:
                self.road = a["road"] or "ALL"
            except TypeError:                                            # that road is not there any more
                pass
        else:
            self.sid = ""
            self.seed = _new_seed() % 100000 + 1
            there = set(M.groups())
            if not self.only & there:
                self.only = there
            if S.why_not(context.scene, self.way):
                self.way = next((w for w in ("ROAD", "QUAY", "QUEUE") if not S.why_not(context.scene, w)), "QUEUE")
        PAGE["many"] = self.sid
        return form_window.open(self, context, width=460, height=560, icon="AUTO", title="Settings of this set" if a else "Many vehicles at once",
                                confirm="Make them anew" if a else "Put them there")

    def draw(self, context):
        from . import ui_vehicles
        ui_vehicles.draw_many(self, context)

    def wishes(self) -> dict:
        if self.way in M.RAILS:
            return M.ask(way=self.way, seed=self.seed, filled=round(self.filled / 100, 3), other_side=self.other_side, tracks=self.tracks, apart=round(self.apart, 2), wagons=self.wagons)
        kit = next((k for k in kits() if k.name == self.kit), None) if self.paint == "KIT" else None
        colour = PG.colour_of(self.colour) if self.paint == "ONE" else ""
        if self.paint == "ONE" and not colour:
            raise ValueError(PG.NO_COLOUR.format(self.colour))
        if self.paint == "KIT" and kit is None:
            raise ValueError("Pick a brand kit first")
        return M.ask(way=self.way, seed=self.seed, number=self.number, gap=round(self.gap, 2), filled=round(self.filled / 100, 3), bay=round(self.bay, 2),
                     deep=round(self.deep, 2), angle=round(self.angle, 1), other_side=self.other_side, only=tuple(g for g in SP.GROUPS if g in self.only),
                     scheme="white" if self.paint == "WHITE" else "", colour=colour,
                     kit=[kit.name, PG.colour_of(kit.color1), PG.colour_of(kit.color2)] if kit else "", road="" if self.road == "ALL" else self.road)

    def execute(self, context):
        try:
            a = self.wishes()
            why = S.why_not(context.scene, a["way"]) or M.nothing(a)
        except ValueError as exc:
            why = str(exc)
        if why:
            self.report({"ERROR"}, why)
            return {"CANCELLED"}
        old = S.wishes(context.scene, self.sid) if self.sid else None
        if a["way"] in ("QUEUE", "BAYS", "YARD"):
            if old is None or old["way"] != a["way"] or not old["line"]:
                from . import vehicle_hold
                PAGE["ask"], PAGE["ask_sid"] = a, self.sid
                vehicle_hold.start_soon("fresing.veh_line")
                return {"FINISHED"}
            a.update(line=old["line"], z=old["z"])
        return put_many(self, context, a, self.sid)


def put_many(op, context, a: dict, sid: str = "", shuffle: bool = False) -> set:
    """Make or make anew a set with the waiting cursor and one undo step; shapes that are new on this PC are made first."""
    try:
        with wait_cursor(context):
            a = S.next_draw(context.scene, sid) if shuffle else a
            planned = S.plan(context.scene, a, sid)
    except ValueError as exc:
        op.report({"ERROR"}, str(exc))
        return {"CANCELLED"}
    specs = [p.spec for p in planned["puts"]]
    if vehicle_ahead.ahead.missing(specs, vehicle_ahead.folder()):
        planned = None                                                   # (time goes by while they are made: it is worked out again)

    def now(op, context) -> set:
        if sid and S.wishes(context.scene, sid) is None:                       # (undone or removed while its shapes were made)
            return {"CANCELLED"}
        wm = context.window_manager
        t0 = time.perf_counter()
        wm.progress_begin(0, 100)
        try:
            go = lambda u: wm.progress_update(int(100 * u))                              # noqa: E731
            _sid, n, words = S.make(context.scene, a, sid, go, planned)
        except ValueError as exc:
            op.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        finally:
            wm.progress_end()
        from .ops_panels import undo_step
        undo_step("Shuffle vehicles" if shuffle else "Many vehicles")
        print(f"Fresing Render: {plural(n, 'vehicle')} in {time.perf_counter() - t0:.1f} s")
        op.report({"INFO"} if n else {"WARNING"}, f"{plural(n, 'vehicle')}" + "".join(f". {w}" for w in words))
        return {"FINISHED"}

    return vehicle_ahead.when_ready(op, context, specs, now, plural(len(specs), "vehicle"))


class _Set(_Base):
    sid: StringProperty(options={"SKIP_SAVE", "HIDDEN"}, description="Which set")


class FRESING_OT_veh_shuffle(_Set, bpy.types.Operator):
    """Other vehicles on these places, each time you press it. What you changed or moved yourself stays, and what you deleted stays away"""
    bl_idname = "fresing.veh_shuffle"
    bl_label = "Shuffle"
    bl_options = set()

    def execute(self, context):
        if S.wishes(context.scene, self.sid) is None:
            return {"CANCELLED"}
        return put_many(self, context, {}, self.sid, True)


class FRESING_OT_veh_set_select(_Set, bpy.types.Operator):
    """Selects every vehicle of this set: then change them all at once, or set their lamps"""
    bl_idname = "fresing.veh_set_select"
    bl_label = "Select them"
    bl_options = {"UNDO"}

    def execute(self, context):
        got = S.members(context.scene, self.sid)
        for o in list(context.selected_objects):
            o.select_set(False)
        for o in got:
            if o.visible_get():
                o.select_set(True)
        if got:
            context.view_layer.objects.active = got[0]
        return {"FINISHED"}


class FRESING_OT_veh_set_remove(_Set, bpy.types.Operator):
    """Takes all vehicles of this set out of the project, also those you changed yourself"""
    bl_idname = "fresing.veh_set_remove"
    bl_label = "Remove them"
    bl_options = {"UNDO"}

    def execute(self, context):
        self.report({"INFO"}, f"{plural(S.remove_set(context.scene, self.sid), 'vehicle')} removed")
        return {"FINISHED"}


# ---------------------------------------------------------------------------
# for tests, the tour and the PC check
# ---------------------------------------------------------------------------

def own_test(folder: str = "") -> str:
    """Task 0883m, the tour's and the PC check's: a vehicle of every type saved as Save as mine… does, read back the same, copied, renamed, deleted."""
    import shutil
    import tempfile

    from ..core.vehicles import own as OW
    from .. import __version__
    tmp = tempfile.mkdtemp(prefix="fr_own_", dir=folder or None)
    try:
        app, groups = __version__, M.groups()
        for g in groups:
            sp = SP.random_spec(5, {"group": g})
            path = OW.save(sp, tmp, f"Mine {g}", app)
            if SP.write(OW.load(path, app)) != SP.write({**sp, "state": "AUTO"}):
                raise RuntimeError(f"a saved vehicle ({g}) came back as another one")
            again = OW.rename(OW.copy(path, app=app), f"Copy {g}")
            OW.delete(again)
        if len(os.listdir(tmp)) != len(groups):
            raise RuntimeError(f"{len(os.listdir(tmp))} files instead of {len(groups)}")
        return f"{plural(len(groups), 'type')} saved and read back; {plural(len(OW.ready()), 'ready-made vehicle')}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def set_up_test(scene) -> dict:
    """The tour's and the PC check's vehicles: a queue on a level floor, one of them made another by hand, and one put down alone."""
    d = SP.design("truck_town")                                          # (one cab for all of them: it is there after about 15 s, once per PC)
    sid, n, _w = S.make(scene, M.ask(way="QUEUE", seed=7, number=4, design=d.id, line=((-60.0, -14.0), (6.0, -14.0))))
    one = S.members(scene, sid)[0]
    S.change_all(scene, [(one, PG.another(B.spec(one), 11, {"design"}))])
    alone = S.put(scene, {**PG.sample(d), "state": "HAZARD"}, 4.0, 14.0, 0.4)
    return {"set": sid, "n": n, "changed": one.name, "alone": alone.name}



def test_camera(scene, name: str):
    """A camera at the height of a person's eyes a few steps up, over the whole of ``set_up_test``."""
    from mathutils import Matrix, Vector
    from . import cameras
    bpy.context.view_layer.update()
    cam = cameras.add_camera(scene, "FRONT", 32.0, name)
    at, to = Vector((24.0, 30.0, 8.0)), Vector((-7.0, -4.0, 1.0))
    cam.matrix_world = Matrix.Translation(at) @ (to - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.clip_end = max(cam.data.clip_end, 500.0)
    scene.camera = cam
    return cam


def faults(scene) -> list:
    """What is wrong with ``set_up_test``'s vehicles (tour, PC check)."""
    out = []
    there = S.sets(scene)
    sid = next(iter(there), "")
    got = S.members(scene, sid) if sid else []
    if len(got) != 4:
        out.append(f"{len(got)} vehicles in the queue instead of 4")
    alone = [r for r in B.vehicles(scene) if r not in got]
    if len(alone) != 1 or B.spec(alone[0]).get("state") != "HAZARD":
        out.append("the vehicle that stands alone is gone, or its hazard lamps are off")
    if got and sum(1 for r in got if S.by_hand(r)) != 1:
        out.append("the one changed by hand is not known as such")
    for r in (*got, *alone):
        if abs(r.matrix_world.translation.z) > .02:
            out.append(f"{r.name} does not stand on the floor")
    return out


def told(scene) -> str:
    return f"{plural(len(B.vehicles(scene)), 'vehicle')}, one with its hazard lamps on, one changed by hand"

CLASSES = (FRESING_OT_veh_page, FRESING_OT_veh_pick, FRESING_OT_veh_set, FRESING_OT_veh_lock, FRESING_OT_veh_random,
           FRESING_OT_veh_paint, FRESING_MT_veh_colours, FRESING_MT_veh_kits, FRESING_MT_veh_ready, FRESING_MT_veh_logos, FRESING_MT_veh_lamps,
           FRESING_OT_veh_another, FRESING_OT_veh_newest, FRESING_OT_veh_state, FRESING_OT_veh_remove, FRESING_OT_veh_swap_quay,
           FRESING_OT_veh_many, FRESING_OT_veh_shuffle, FRESING_OT_veh_set_select, FRESING_OT_veh_set_remove)


def register() -> None:
    WM = bpy.types.WindowManager
    WM.fr_v_dirt = FloatProperty(name="Dirt", min=0.0, max=100.0, precision=0, subtype="PERCENTAGE", get=_dirt_get, set=_dirt_set,
                                 description="How dirty it is: 0 = just washed, 25 = as most on the road, 100 = off a building site")
    WM.fr_v_name = StringProperty(name="Name", get=_name_get, set=_name_set, description="A name or a brand kit's name: the kit's logo, or these letters, go on the vehicle")
    for w, label in COLOURS.items():
        get, put, text, typed = _colour(w)
        setattr(WM, f"fr_v_{w}", FloatVectorProperty(name=label, size=3, subtype="COLOR", min=0.0, max=1.0, get=get, set=put,
                                                     description="Any colour you like. Click it to pick one"))
        setattr(WM, f"fr_v_{w}_ral", StringProperty(name=f"{label}, RAL", get=text, set=typed,
                                                    description="Type a RAL number, such as 5010, or a colour as #1A2B3C"))


    WM.fr_v_next_random = BoolProperty(name="Each next one at random", default=False, options={"SKIP_SAVE"},
                                       description="With Keep open: after every click another vehicle hangs on the mouse. What you locked (the "
                                                   "small locks beside the choices) stays")
    from . import ops_train_page, ops_truck_page
    ops_truck_page.register()
    ops_train_page.register()


def unregister() -> None:
    from . import ops_train_page, ops_truck_page
    ops_truck_page.unregister()
    ops_train_page.unregister()
    PAGE["page"], PAGE["show"] = None, None
    for name in ("fr_v_dirt", "fr_v_next_random", "fr_v_name", *(f"fr_v_{w}{e}" for w in COLOURS for e in ("", "_ral")), *NUMBERS):
        try:
            delattr(bpy.types.WindowManager, name)
        except AttributeError:
            pass
    NUMBERS.clear()
    VP.unregister()
