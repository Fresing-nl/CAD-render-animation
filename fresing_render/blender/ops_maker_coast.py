"""The Outdoor tab's beach (task 0873a): **Beach…** (a window with its choices; ``maker_coast.make``), **Water level…** and
the three places for the machine. Drawn by ``ui_maker_outdoor.draw_area`` (``draw_buttons``)."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty

from ..core import coast as C
from ..core import terrain as T
from . import maker_coast as MC
from . import maker_window
from . import units_fields as UF
from .ops_maker_terrain import _report_error, end_tool, frame_on_terrain

TIDE_ITEMS = [("LOW", "Low tide", "The sea at low water, 0.7 m under mean sea level: the whole wet beach lies bare", 0),
              ("MIDDLE", "Middle", "The sea at mean sea level", 1),
              ("HIGH", "High tide", "The sea at high water, 1 m above mean sea level: only the dry beach is left", 2),
              ("TYPED", "Typed", "The height typed below, counted from mean sea level", 3)]


def _tide():
    return EnumProperty(name="Water level", default="MIDDLE", items=TIDE_ITEMS,
                        description="How high the sea stands on the beach. You can change it later with Water level…")


class FRCoastLengths(bpy.types.PropertyGroup):
    """The lengths of the two windows, shown in the user's units (``units_fields``); the operators take them over below."""

    width: FloatProperty(
        name="Beach width", default=140.0, min=40.0, max=400.0, subtype="DISTANCE", unit="LENGTH",
        description="From the foot of the dunes to the water at low tide. With a very flat slope it becomes as wide as "
                    "the wet beach needs")
    sea: FloatProperty(
        name="Into the sea", default=250.0, min=20.0, max=800.0, subtype="DISTANCE", unit="LENGTH",
        description="How far the ground goes on under water beyond low tide. A machine can stand anywhere on it; "
                    "beyond it lies the sea's own bed")
    along: FloatProperty(
        name="Along the coast", default=250.0, min=100.0, max=1024.0, subtype="DISTANCE", unit="LENGTH",
        description="How long a stretch of coast you can stand on and change by hand")
    land: FloatProperty(
        name="Land behind the dunes", default=100.0, min=50.0, max=300.0, subtype="DISTANCE", unit="LENGTH",
        description="How far the ground goes on inland: nearly flat grass with a farm track, on the same ground as the "
                    "beach and the sea bed")
    level: FloatProperty(
        name="Above mean sea level", default=0.0, min=-6.0, max=2.5, subtype="DISTANCE", unit="LENGTH",
        description="The sea's height when Water level is Typed: 0 is mean sea level (Middle), above 0 is higher, "
                    "below 0 is lower")


LENGTHS = ("width", "sea", "land", "along", "level")
for _k in LENGTHS:
    UF.twin(FRCoastLengths, _k, "distance", precision=2 if _k == "level" else 0)


def _with_lengths(cls, *keys: str) -> None:
    """The operator ``cls`` and its window's values get these lengths with their shown fields."""
    own = FRCoastLengths.__annotations__
    cls.__annotations__.update({n: own[n] for k in keys for n in (k, k + "_u", k + "_u_i")})
    for ident in (cls.__name__, "FRESING_PG_form_" + cls.bl_idname.replace(".", "_")):
        UF.FORM_OF[ident] = "FRCoastLengths"


class FRESING_OT_coast_make(bpy.types.Operator):
    """Makes a typical sandy beach round the machine: dunes, dry and wet beach, sand bars and the sea bed, painted and
    planted, with the sea in it. Pick a few choices in the window that opens. It replaces the ground that is there
    (Ctrl+Z brings that back); afterwards every brush, road, plant and paint works on it"""

    bl_idname = "fresing.coast_make"
    bl_label = "Beach…"
    fr_form = "window"
    bl_options = {"REGISTER", "UNDO"}

    dunes: EnumProperty(
        name="Dunes", default="LOW", description="What lies behind the beach",
        items=[("NONE", "None", "Flat, grassy land behind the beach", 0),
               ("LOW", "Low", "Dunes of about 8 m above the sea", 1),
               ("HIGH", "High", "Dunes of about 16 m above the sea", 2)])
    slope: FloatProperty(
        name="Slope, 1 in", default=40.0, min=10.0, max=100.0, precision=0, step=100,
        description="How flat the wet beach falls to the sea: 1 in 40 drops 1 m over 40 m. A larger number is flatter")
    bars: IntProperty(
        name="Sand bars under water", default=2, min=0, max=3,
        description="How many sand bars lie under water along the beach, each with a deeper trough on the land's side. "
                    "The third lies about 400 m out: the ground must go far enough into the sea")
    tide: _tide()
    seed: IntProperty(
        name="Another beach", default=1, min=0, max=100000,
        description="Another number gives another beach of the same kind: other dunes, other bends in the water line and "
                    "the bars")
    entrance: BoolProperty(
        name="Way down with a hard track", default=True,
        description="A beach entrance: a concrete track from the farm track down through the dunes to the beach. The track is "
                    "a road of step 6: move it, widen it or take it out there")
    gap: BoolProperty(
        name="Gap for a machine of 20 m", default=True,
        description="A gap 24 m wide straight through the dunes behind the machine, its floor gentle: one straight line then "
                    "goes from the sea bed over the beach to the field behind. Without dunes nothing is in the way")
    plants: BoolProperty(
        name="Dune plants", default=True,
        description="Marram grass and low bushes on the dunes, as two layers of step 5")
    beyond: BoolProperty(
        name="Coast goes on beyond", default=True,
        description="Draws the same coast on to the left, the right and inland, so the beach is no island in the picture. "
                    "It is only to look at: a machine does not stand on it")

    @classmethod
    def poll(cls, context):
        return context.scene is not None

    def invoke(self, context, event):
        from . import form_window
        c = MC.current(context.scene)
        if c is not None:                              # the choices of the beach that is there
            for k in FIELDS:
                setattr(self, k, getattr(c, k))
        return form_window.open(self, context, width=440, height=550, title="Beach", confirm="Make beach", icon="MOD_OCEAN")

    def draw(self, context):
        lay = self.layout
        lay.label(text="Dunes")
        lay.row(align=True).prop(self, "dunes", expand=True)
        col = lay.column(align=True)
        UF.prop(col, self, "width", "Beach width")
        col.prop(self, "slope")
        col = lay.column(align=True)
        col.prop(self, "bars")
        UF.prop(col, self, "sea", "Into the sea")
        lay.label(text="Water level")
        lay.row(align=True).prop(self, "tide", expand=True)
        row = lay.row()
        row.active = self.tide == "TYPED"
        UF.prop(row, self, "level", "Above mean sea level")
        col = lay.column(align=True)
        UF.prop(col, self, "land", "Land behind the dunes")
        UF.prop(col, self, "along", "Along the coast")
        lay.prop(self, "seed")
        col = lay.column(align=True)
        for k in ("gap", "entrance", "plants", "beyond"):
            col.prop(self, k)

    def execute(self, context):
        scene = context.scene
        end_tool()
        try:
            c = C.Coast(**{k: getattr(self, k) for k in FIELDS})
            notes = MC.make(scene, c)
        except (C.CoastError, T.TerrainError) as exc:
            return _report_error(self, exc)
        text = f"Beach made: {C.summary(c)}" + "".join(f"; {n}" for n in notes)
        self.report({"WARNING"} if notes else {"INFO"}, text)
        if maker_window.window() is not None:
            frame_on_terrain(scene)
        maker_window.say(text)
        maker_window.redraw()
        return {"FINISHED"}


FIELDS = ("dunes", "width", "slope", "bars", "sea", "along", "land", "tide", "level", "seed", "gap", "entrance", "plants", "beyond")


class _OnBeach:
    @classmethod
    def poll(cls, context):
        return context.scene is not None and MC.current(context.scene) is not None


class FRESING_OT_coast_water(_OnBeach, bpy.types.Operator):
    """Puts the sea at another height on this beach: low, middle or high tide, or a height you type. The ground, the
    plants and the machine stay as they are"""

    bl_idname = "fresing.coast_water"
    bl_label = "Water level…"
    fr_form = "window"
    bl_options = {"REGISTER", "UNDO"}

    tide: _tide()

    def invoke(self, context, event):
        from . import form_window
        c = MC.current(context.scene)
        self.tide, self.level = c.tide, c.level
        return form_window.open(self, context, width=400, height=190, title="Water level", confirm="Set the water",
                                icon="MOD_OCEAN")

    def draw(self, context):
        lay = self.layout
        lay.row(align=True).prop(self, "tide", expand=True)
        row = lay.row()
        row.active = self.tide == "TYPED"
        UF.prop(row, self, "level", "Above mean sea level")

    def execute(self, context):
        try:
            MC.set_water(context.scene, self.tide, float(self.level))
        except C.CoastError as exc:
            return _report_error(self, exc)
        self.report({"INFO"}, f"The sea stands at {C.TIDE_WORDS[self.tide]} now")
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_coast_machine(_OnBeach, bpy.types.Operator):
    """Puts the machine on the beach, standing on the sand and leaning with it. Drag over the ground in Place moves it
    anywhere else, also under water"""

    bl_idname = "fresing.coast_machine"
    bl_label = "Put the machine on the beach"
    bl_options = {"REGISTER", "UNDO"}

    where: EnumProperty(
        name="Where", default="DRY", description="Where on the beach the machine is put",
        items=[("DRY", "Dry beach", "Between the dunes and high water", 0),
               ("WATER_LINE", "Water line", "Its middle on the edge of the water", 1),
               ("IN_WATER", "In the water", "Its middle in about 1 m of water", 2),
               ("INLAND", "Behind the dunes", "On the flat land past the farm track", 3)])

    @classmethod
    def description(cls, context, p):
        return {"DRY": "Puts the machine on the dry beach, where the beach was made round it",
                "WATER_LINE": "Puts the machine's middle on the edge of the water, leaning with the sand",
                "IN_WATER": "Drives the machine into the sea: its middle stands in about 1 m of water, on the sand under it",
                "INLAND": "Puts the machine on the flat land behind the dunes, past the farm track: in line with the gap"
                }[p.where] + ". Ctrl+Z puts it back"

    def execute(self, context):
        try:
            text = MC.put_machine(context.scene, self.where)
        except (C.CoastError, T.TerrainError) as exc:
            return _report_error(self, exc)
        self.report({"INFO"}, text)
        maker_window.say(text)
        maker_window.redraw()
        return {"FINISHED"}


def draw_buttons(col, context) -> None:
    """The beach's rows in "1 Ground area"."""
    c = MC.current(context.scene)
    row = col.row(align=True)
    row.operator("fresing.coast_make", text="Beach…" if c is None else "Beach: change it…", icon="MOD_OCEAN")
    if c is None:
        return
    row.operator("fresing.coast_water")
    for pair in ((("INLAND", "Behind the dunes"), ("DRY", "Dry beach")),
                 (("WATER_LINE", "Water line"), ("IN_WATER", "In the water"))):
        row = col.row(align=True)
        for key, name in pair:
            row.operator("fresing.coast_machine", text=name).where = key


_with_lengths(FRESING_OT_coast_make, *LENGTHS)
_with_lengths(FRESING_OT_coast_water, "level")

CLASSES = (FRCoastLengths, FRESING_OT_coast_make, FRESING_OT_coast_water, FRESING_OT_coast_machine)
