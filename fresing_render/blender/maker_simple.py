"""The Surroundings maker's Simple page, Workshop tab (task 0620d): a rectangle, the doors, the detail → **Make the
workshop**. ``draw(layout, context)`` is what ``ui_maker.py`` (0620c) draws on the Simple page.

The numbers of the form are not saved with the project (they are a form, like Make a crane): ``wm.fresing_maker_simple``.
Making the workshop is ``maker_workshop.new_from`` of ``core.workshop.rectangle`` plus the doors (roller doors spread
evenly along the long wall, one personnel door beside the first; a shed gets personnel doors). The one-click hall
background (5 Scene & Render > Background & surroundings) is switched to the plain colour and the page says so
(owner's Q2, 11 Dec 2026) – only the background's own choice is set, ``world.py`` / ``surroundings.py`` are not touched.
"""

from __future__ import annotations

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty, FloatProperty, FloatVectorProperty, IntProperty, StringProperty

from . import units_fields as UF
from ..core import surroundings as S
from ..core import workshop as W
from . import maker_workshop as MW
from . import ops_maker_presets as OMP

SAID: dict = {"line": "", "text": ""}   # the line under the button (the panel stays still: its row is always there)
#                                         and the workshop's stored text it was said for (task 0700: shown only while
#                                         that workshop still stands – not after an undo, another project, a change)

START = [("RECT", "A rectangle", "A one-room workshop with the width, depth and eaves you give"),
         ("PLAN", "My plan", "Draw the walls over your floor plan (More: step 2 Walls)"),
         ("PRESET", "A preset", "A ready-made hall sized round the machine, or a workshop you, your department or "
                                "your company saved")]
ROOFS = [("pitched", "Pitched", "Two slopes with a ridge"), ("flat", "Flat", "A flat roof with a parapet"),
         ("mono", "One slope", "One sloping roof")]
MAX_DOORS = 8


def _hall(i: int) -> dict:
    """Task 0625b: a ready-made hall's width / depth / eaves – the number the machine gives until one is typed."""
    return {"get": lambda self: OMP.size_of(self)[i], "set": lambda self, v: OMP.set_size(self, i, v)}


class FRMakerSimple(bpy.types.PropertyGroup):
    start: EnumProperty(name="Start from", default="RECT", items=START,
                        description="Where the walls come from: a rectangle you size here, or drawn over your plan")
    width: FloatProperty(name="Width", default=30.0, min=1.0, max=500.0, precision=2, subtype="DISTANCE",
                         unit="LENGTH", description="The length along the front (x), between the wall centre lines")
    depth: FloatProperty(name="Depth", default=20.0, min=1.0, max=500.0, precision=2, subtype="DISTANCE",
                         unit="LENGTH", description="The length from front to back (y), between the wall centre lines")
    eaves: FloatProperty(name="Eaves", default=6.0, min=2.2, max=40.0, precision=2, subtype="DISTANCE",
                         unit="LENGTH", description="The height of the walls under the roof. A shed is 2.5 m, a "
                                                    "workshop 6 m, a tall hall 9 m or more")
    roof: EnumProperty(name="Roof", default="pitched", items=ROOFS, description="The shape of the roof")
    pitch: FloatProperty(name="Pitch", default=10.0, min=1.0, max=45.0, precision=1,
                         description="How steep a sloping roof is, in degrees")
    doors: IntProperty(name="Doors", default=2, min=0, max=MAX_DOORS,
                       description="How many doors in the long front wall, spread evenly. A hall gets roller doors "
                                   "and one personnel door beside the first; a shed gets personnel doors")
    crane: BoolProperty(name="Overhead crane", default=False,
                        description="An overhead crane on a runway along the hall, made with the workshop. Its size "
                                    "follows the hall: 5 t with one girder up to 12 m span, else 10 t with two, "
                                    "in a small workshop a light crane under the roof – change it in More, step 6 Cranes")
    # ---- task 0625b: Start from A preset (ops_maker_presets.py) and More's Replace / Add ----
    preset: StringProperty(name="Workshop", default="builtin:FACTORY",
                           description="The picked ready-made hall or saved workshop")
    hall_auto: BoolProperty(name="Size by the machine", default=True,
                            description="The hall is as big as the machine needs. Type a width, depth or eaves above "
                                        "to choose it yourself; tick this to go back")
    hall_own: FloatVectorProperty(size=3, default=(36.0, 24.0, 7.0), options={"HIDDEN"},
                                  description="The width, depth and eaves typed for a ready-made hall")
    hall_width: FloatProperty(name="Width", min=8.0, max=500.0, precision=2, subtype="DISTANCE", unit="LENGTH",
                              description="The hall's length along the front (x). It follows the machine until you "
                                          "type one", **_hall(0))
    hall_depth: FloatProperty(name="Depth", min=8.0, max=500.0, precision=2, subtype="DISTANCE", unit="LENGTH",
                              description="The hall's length from front to back (y). It follows the machine until you "
                                          "type one", **_hall(1))
    hall_eaves: FloatProperty(name="Eaves", min=4.0, max=40.0, precision=2, subtype="DISTANCE", unit="LENGTH",
                              description="The height of the hall's walls under the roof. It follows the machine "
                                          "until you type one", **_hall(2))
    hall_crane: BoolProperty(name="Overhead crane", default=False,
                             description="An overhead crane on a runway along the hall, sized by the hall. On for the "
                                         "CNC and the assembly hall; change it in More, step 6 Cranes")
    how: EnumProperty(name="The workshop here", default="REPLACE", items=OMP.HOW,
                      description="What Use a saved workshop does with the workshop this project has")


def register_props() -> None:
    bpy.types.WindowManager.fresing_maker_simple = bpy.props.PointerProperty(type=FRMakerSimple)
    for lst in (bpy.app.handlers.load_post, bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        if _after_load not in lst:
            lst.append(_after_load)


def unregister_props() -> None:
    for lst in (bpy.app.handlers.load_post, bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        while _after_load in lst:
            lst.remove(_after_load)
    if hasattr(bpy.types.WindowManager, "fresing_maker_simple"):
        del bpy.types.WindowManager.fresing_maker_simple


def rectangle_of(ws) -> dict | None:
    """Task 0700 (0664 row 14): the Simple page's numbers of a workshop that is one rectangular room with its walls
    along x and y (what Make the workshop makes) – ``{width, depth, eaves, roof, pitch, doors}`` – else None."""
    if ws is None or len(ws.rooms) != 1 or len(ws.nodes) != 4 or len(ws.walls) != 4:
        return None
    pts = list(ws.nodes.values())
    xs = sorted({round(p[0], 6) for p in pts})
    ys = sorted({round(p[1], 6) for p in pts})
    if len(xs) != 2 or len(ys) != 2:
        return None
    r = ws.rooms[0]
    rollers = sum(1 for o in ws.openings if o.kind == "roller")
    doors = rollers or sum(1 for o in ws.openings if o.kind == "door")
    out = {"width": xs[1] - xs[0], "depth": ys[1] - ys[0], "eaves": r.eaves, "doors": min(doors, MAX_DOORS)}
    if r.roof in {k for k, _n, _d in ROOFS}:
        out["roof"] = r.roof
    if isinstance(r.pitch, (int, float)) and 1.0 <= r.pitch <= 45.0:
        out["pitch"] = float(r.pitch)
    return out


def fill_form(scene, f=None) -> bool:
    """The form shows the workshop that stands (when it is a rectangle the page can make). True when it was filled."""
    try:
        got = rectangle_of(MW.get(scene))
    except Exception:  # noqa: BLE001 - a workshop whose text cannot be read: the form stays
        return False
    if got is None:
        return False
    f = f or form()
    for k, v in got.items():
        if getattr(f, k) != v:
            setattr(f, k, v)
    return True


@persistent
def _after_load(*_args):
    """Another project, an undo or a redo: the page's line belongs to the workshop it was said for, and the form shows
    the workshop that stands now (the form is not saved with a project – it came back at its defaults)."""
    try:
        scene = bpy.context.scene
        if scene is None:
            return
        if SAID["text"] != MW.state(scene).workshop:
            SAID.update(line="", text="")
        if bpy.context.window_manager is not None and MW.has_workshop(scene):
            fill_form(scene)
    except Exception as exc:  # noqa: BLE001 - a handler never stops a load
        print("Fresing Render: the Simple page's form not filled:", exc)


def form(context=None) -> FRMakerSimple:
    return (context or bpy.context).window_manager.fresing_maker_simple


# ---------------------------------------------------------------------------------------------------------- the making

def door_row(ws: W.Workshop, count: int) -> str:
    """Puts ``count`` doors into the room's front wall (the long one of ``wAB`` / ``wBC``) of a rectangle made with
    ``doors=False``: roller doors spread evenly + one personnel door beside the first, a shed gets personnel doors.
    Returns a line for what could not be put there ('' = all)."""
    if count <= 0:
        return ""
    r = ws.rooms[0]
    ab = ws.wall("wAB")
    bc = ws.wall("wBC")
    la = _length(ws, ab)
    lb = _length(ws, bc)
    wall, along = (ab, la) if la >= lb else (bc, lb)
    slot = along / count
    hall = r.eaves > 3.0 + W.EPS and slot * 0.7 >= 2.5
    lost = 0
    spans = []
    posts = _column_spans(ws, wall)
    for i in range(count):
        at = slot * (i + 0.5)
        if hall:
            width = min(W.OPENINGS["roller"].width + (1.0 if r.eaves > 8 else 0.0), slot * 0.7)
            height = min(r.eaves - 1.0, width * 1.1)
            kind = "roller"
        else:
            width = min(0.9, slot - 1.0)
            height = min(2.0, r.eaves - 0.3)
            kind = "door"
        if width < 0.6 or height < 1.0:
            lost += 1
            continue
        at = _between(at, width, HOOD if hall else 0.0, posts, spans, along)
        ws.add_opening(wall.id, at, kind, width=width, height=height)
        spans.append((at - width / 2, at + width / 2))
    if hall and spans:                                  # one personnel door beside the first roller door
        at = spans[0][1] + 1.2
        right = spans[1][0] if len(spans) > 1 else along - 0.5
        off = _between(at, W.OPENINGS["door"].width, LEAF, posts, spans, along)
        at = off if off + 0.5 < right - 0.3 else at
        if at + 0.5 < right - 0.3:
            ws.add_opening(wall.id, at, "door")
        else:
            lost += 1
    return f"{lost} door{'s' if lost != 1 else ''} did not fit." if lost else ""


HOOD = 0.16             # m: a roller door's roll and guides stand this far past its opening
LEAF = 0.08             # m: an open leaf with its handle stands this far past its opening


def _column_spans(ws: W.Workshop, wall) -> list:
    """Task 0834a: the stretches (from, to) of ``wall``, measured from its corner a, that a column of the hall stands
    in front of."""
    import math
    r = ws.rooms[0]
    ax, ay = ws.nodes[wall.a]
    bx, by = ws.nodes[wall.b]
    n = math.hypot(bx - ax, by - ay) or 1.0
    dx, dy = (bx - ax) / n, (by - ay) / n
    h, b = W._section(r.column_section, r.eaves)[:2]
    b += 0.16                                                      # (its base plate)
    return [(s - b / 2, s + b / 2) for x, y, _top in W.column_points(ws, r.id)
            for s, off in [((x - ax) * dx + (y - ay) * dy, abs((y - ay) * dx - (x - ax) * dy))]
            if off < wall.thickness / 2 + h + 0.05]


def _between(at: float, width: float, more: float, posts: list, spans: list, along: float) -> float:
    """Task 0834a: the place nearest ``at`` where a door ``width`` wide (its gear reaches ``more`` past it) has no
    column in front of it and stays clear of the doors at ``spans`` and of the wall's ends; ``at`` when there is
    none."""
    half = width / 2 + more + 0.02
    if not any(a < at + half and b > at - half for a, b in posts):
        return at
    free = [x for a, b in posts for x in (a - half - 1e-6, b + half + 1e-6)
            if x - half > 0.3 and x + half < along - 0.3
            and not any(p < x + half and q > x - half for p, q in posts)
            and not any(p < x + half + 0.3 and q > x - half - 0.3 for p, q in spans)]
    return round(min(free, key=lambda x: abs(x - at)), 3) if free else at


def _length(ws: W.Workshop, wall) -> float:
    import math
    ax, ay = ws.nodes[wall.a]
    bx, by = ws.nodes[wall.b]
    return math.hypot(bx - ax, by - ay)


def hall_background_off(scene) -> bool:
    """The one-click hall background (Factory, CNC, Assembly, Warehouse, Workshop with overhead crane, the exhibition
    stand) is replaced by the plain colour – the workshop is the surroundings now. True when it was on."""
    s = scene.fresing
    if s.background in S.INDOOR_KINDS:
        from . import bg_workshop
        bg_workshop.let_go(scene)                     # (task 0639a: the workshop just made is not the background's)
        s.background = "COLOR"
        return True
    return False


def make(scene, width: float, depth: float, eaves: float, roof: str = "pitched", pitch: float = 10.0,
         doors: int = 2, crane: bool = False, own_eaves: bool = False) -> str:
    """The workshop of the Simple page, built whole – with ``crane`` an overhead crane in it by the hall's size (task
    0623b, the owner's Q7), clear of its doors (task 0834a: ``core.workshop_runway.fit_new``; ``own_eaves``: the user
    typed the eaves height, so it stays). Returns the line the page shows."""
    ws = W.rectangle(width, depth, eaves=eaves, roof=roof, pitch=pitch, name="Workshop", doors=False)
    lost = door_row(ws, doors)
    _round_the_model(scene, ws, width, depth)
    stops = [p for p in W.check(ws) if p.stops]
    if stops:
        raise MW.WorkshopError(stops[0].sentence(MW._show))
    from . import ui_maker_mezz
    ui_maker_mezz.new_steel(ws)                       # task 0624b: a new workshop starts with its roof steel (Q2)
    crane_line = _crane_in(ws, not own_eaves) if crane else ""
    eaves = ws.rooms[0].eaves
    MW.new_from(scene, ws)
    off = hall_background_off(scene)
    from ..core import units
    line = (f"Made a workshop of {units.show(width, 'distance')} by {units.show(depth, 'distance')}, "
            f"eaves {units.show(eaves, 'distance')}.")
    if crane:
        line += " " + crane_line
    if off:
        line += " The one-click hall background is off now – the workshop is the surroundings."
    if lost:
        line += " " + lost
    return line


def _crane_in(ws: W.Workshop, raise_eaves: bool) -> str:
    """Task 0834a: one overhead crane by the hall's size put into the workshop just worked out (not yet in the scene),
    clear of its doors; the words for the page's line – with what was changed for it, or what is still in the way."""
    from . import ops_maker_cranes as K
    from ..core import workshop_runway as R
    from ..core import units
    before = W.to_data(ws)
    p, how = R.fit_new(ws, ws.rooms[0].id, lambda w, along: K.by_size(w, w.rooms[0].id, along), raise_eaves)
    if p is None or not p.made:                      # task 0831b: a small workshop gets a light crane
        got = _light_in(W.from_data(before))
        if got is not None:
            ws.__dict__.update(got[0].__dict__)
            return _crane_words(got[1])
    line = _crane_words(p)
    if how == "cross":
        line += " Its runway runs across the hall, on the other two walls, to stay clear of the doors."
    elif how == "eaves":
        line += (f" The eaves are {units.show(ws.rooms[0].eaves, 'distance')} high now, so the runway passes over the "
                 f"doors.")
    elif how == "doors":
        line += " The doors are in the end walls, to stay clear of its runway."
    elif p is not None and p.made:
        bad = R.door_problems(p)
        if bad:
            line += " " + bad[0].sentence(MW._show)
    return line


def _light_in(ws: W.Workshop):
    """(the workshop with a light crane in it, its ``Placed``) or None where none fits either."""
    from ..core import workshop_runway as R
    from ..core import workshop_small as SM
    try:
        e = SM.in_room(ws, ws.rooms[0].id)
    except (W.WorkshopError, IndexError):
        return None
    ws.cranes = [*(ws.cranes if isinstance(ws.cranes, list) else ()), e]
    p = next(q for q in R.plan(ws) if q.id == e["id"])
    if any(x.code == "crane_lamps" for x in p.problems) and R.lamps_clear(ws, p):
        p = next(q for q in R.plan(ws) if q.id == e["id"])
    return ws, p


def _crane_words(p) -> str:
    if p is None or not p.made:
        why = p.problems[0].sentence(MW._show) if p is not None and p.problems else ""
        return ("The crane cannot stand in this hall: " + why) if why else "The crane cannot stand in this hall."
    c = p.crane
    from ..core import units
    if c.kind == "LIGHT":                            # task 0831b
        from ..core import workshop_small as SM
        hook = next((" " + x.sentence(MW._show) for x in p.problems if x.code == "crane_hook_low"), "")
        return (f"With a {c.capacity_t:g} t light crane, span {units.show(c.span, 'distance')}.{hook}"
                + (f" {SM.HANGS}" if c.supports != "COLUMNS" else ""))
    return (f"With a {c.capacity_t:g} t {'single' if c.girders == 1 else 'double'}-girder crane, span "
            f"{units.show(c.span, 'distance')}.")


def _crane(scene) -> str:
    """Task 0623b: one overhead crane in the hall that stands (a ready-made one), by its size; the words for the
    page's line."""
    from . import ops_maker_cranes as K
    ws = MW.get(scene)
    try:
        cid = K.add_by_size(scene, ws.rooms[0].id)
    except (W.WorkshopError, IndexError, AttributeError) as exc:
        return f"No crane: {' '.join(str(exc).split())}"
    p = K.placed_of(scene, cid)
    from ..core import workshop_runway as R
    bad = R.door_problems(p) if p is not None and p.made else []
    return _crane_words(p) + (" " + bad[0].sentence(MW._show) if bad else "")


def _round_the_model(scene, ws, width: float, depth: float) -> None:
    """Task 0620e: the rectangle's middle on the models' middle (their roots), so the machine stands inside the new
    workshop, not in its corner at the origin; task 0746: without a model its middle on the origin, where a model
    imported later lands ("on the floor, centred")."""
    roots = MW.machine_roots(scene)
    if roots:
        cx = sum(r.matrix_world.translation.x for r in roots) / len(roots)
        cy = sum(r.matrix_world.translation.y for r in roots) / len(roots)
    else:
        cx = cy = 0.0
    dx, dy = cx - width / 2, cy - depth / 2
    for k, (x, y) in list(ws.nodes.items()):
        ws.nodes[k] = (x + dx, y + dy)
    for c in ws.columns:
        c.x, c.y = c.x + dx, c.y + dy


class FRESING_OT_ws_make(bpy.types.Operator):
    """Makes the workshop from the numbers above (or the preset picked): four walls, the roof, the floor, columns and
    lamps that go with its size, and the doors. It replaces the workshop you have. Ctrl+Z takes it away again"""

    bl_idname = "fresing.ws_make"
    bl_label = "Make the workshop"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        from . import machine_floor
        f = form(context)
        said = ""
        try:
            with machine_floor.film(context.scene) as film:    # task 0834c: its doors end a built animation – said
                if f.start == "PRESET":                    # task 0625b: a ready-made hall or a saved workshop
                    said, line = OMP.make(context.scene, f)
                else:
                    line = make(context.scene, f.width, f.depth, f.eaves, f.roof, f.pitch, f.doors, f.crane,
                                own_eaves=f.is_property_set("eaves"))
            said, line = film.add(said or line), film.add(line)
        except (W.WorkshopError, OMP.P.PresetError, OSError) as exc:
            SAID["line"] = " ".join(str(exc).split())
            SAID["text"] = MW.state(context.scene).workshop
            self.report({"ERROR"}, SAID["line"])
            return {"CANCELLED"}
        SAID.update(line=said or line, text=MW.state(context.scene).workshop)
        self.report({"INFO"}, line)
        from . import maker_window
        if maker_window.window() is not None:
            maker_window.frame()
        maker_window.redraw()
        return {"FINISHED"}


# -------------------------------------------------------------------------------------------------------- the page

def _hint(layout, context, text: str) -> None:
    from .ui import hint
    hint(layout, context, text)


def draw(layout, context) -> None:
    """The Simple page's body (``ui_maker`` draws the tabs and the Floor plan step above it)."""
    from . import ui_maker_generate
    if ui_maker_generate.simple(layout, context):     # task 0860b: Generate… took the page
        return
    scene = context.scene
    f = form(context)
    box = layout.box()
    col = box.column()
    col.label(text="Make a workshop")
    col.prop(f, "start", text="Start from")
    if f.start == "PLAN":
        _hint(col, context, "Draw the walls over your floor plan: switch to More, step 2 Walls.")
    elif f.start == "PRESET":
        OMP.draw_simple(col, context, f)
    else:
        c = col.column(align=True)
        UF.prop(c, f, "width")
        UF.prop(c, f, "depth")
        UF.prop(c, f, "eaves")
        col.prop(f, "roof")
        if f.roof != "flat":
            UF.prop(col, f, "pitch")
        col.prop(f, "doors")
        col.prop(f, "crane")
        row = col.row()
        row.scale_y = 1.4
        row.operator("fresing.ws_make", icon="HOME", depress=True)
    # one line that is always there: the panel stays still
    have = MW.has_workshop(scene)
    said = SAID["line"] if SAID["text"] == MW.state(scene).workshop else ""
    stands = "Make replaces the workshop you have." if f.start == "PRESET" else "A workshop stands in the scene."
    col.label(text=said or (stands if have else "No workshop yet."),
              icon="INFO" if said else "NONE")
    col.separator()
    row = col.row(align=True)
    row.prop(scene.fresing.maker, "detail", expand=True)
    row = col.row()
    row.scale_y = 1.2
    row.enabled = bool(have) and bool(MW.machine_roots(scene))
    row.operator("fresing.ws_machine", icon="ORIENTATION_GLOBAL")
    if MW.machine_roots(scene):                       # task 0700 (0664 row 23): what Place the machine moves
        _hint(col, context, MW.place_targets(scene, quick=True)[1] + ".")


# task 0536d: the building's sizes in the user's Distances unit, the roof's pitch in his angle unit
UF.twins(FRMakerSimple, "distance", None, "width", "depth", "eaves", "hall_width", "hall_depth", "hall_eaves")
UF.twin(FRMakerSimple, "pitch", "angle", "°")

CLASSES = (FRMakerSimple, FRESING_OT_ws_make)
