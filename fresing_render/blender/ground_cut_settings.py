"""The settings of a look into the ground in the project (task 0869b): ``scene.fresing.ground_cut`` and the two numbers of a Cut the
ground step, found by name (``module_props.py``). What they do: ``ground_cut.py``, ``ground_cut_marks.py`` (the marks)."""

import bpy
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty, FloatProperty, FloatVectorProperty, IntProperty, PointerProperty,
                       StringProperty)

from ..core import ground_marks as GM
from . import props, units_fields


def _look_in_changed(self, context):
    """Task 0869b: a choice of the cut through the ground that needs the ground, the parts or the film read again."""
    from . import ground_cut
    ground_cut.changed(self.id_data)


def _look_in_drawn(self, context):
    """Task 0869b: a choice of the cut that only draws it otherwise."""
    from . import ground_cut
    ground_cut.changed(self.id_data, solve_again=False)


def _marks_moved(self, context):
    from . import ground_cut
    ground_cut.move_marks(self.id_data)


def _soil_kinds():
    from ..core import ground_cut as G
    return [(k.id, k.name, k.about, n) for n, k in enumerate(G.KINDS)]


class FRGroundLayer(bpy.types.PropertyGroup):
    """Task 0869b: a layer of the ground, from the surface down (``core/ground_cut.KINDS``)."""
    name: StringProperty(name="Name", default="", update=_look_in_drawn,
                         description="Your own name for this layer, for example Stiff clay. It stands in the picture. Empty: the "
                                     "name of its kind")
    kind: EnumProperty(name="Kind", items=_soil_kinds(), default="SAND", update=_look_in_drawn,
                       description="What this layer is made of: its colour and grain")
    thick: FloatProperty(name="Thickness", default=1.0, min=0.02, soft_max=10.0, max=1000.0, subtype="DISTANCE", unit="LENGTH",
                         step=5, precision=2, update=_look_in_drawn,
                         description="How thick the layer is. The last one goes on downwards for ever")
    own_colour: BoolProperty(name="Own colour", default=False, update=_look_in_drawn,
                             description="Gives the layer the colour beside it instead of the usual one for its kind")
    colour: FloatVectorProperty(name="Colour", subtype="COLOR", size=3, min=0.0, max=1.0, default=(0.4, 0.285, 0.155),
                                update=_look_in_drawn, description="The layer's own colour, used when Own colour is ticked")


class FRGroundCut(bpy.types.PropertyGroup):
    """Task 0869b: a look into the ground (``blender/ground_cut.py``)."""
    on: BoolProperty(name="Cut the ground open", default=False, update=_look_in_changed,
                     description="Opens the ground beside the machine: you see the layers, the slot and the cable in it. Your "
                                 "choices stay when it is off")
    open: FloatProperty(name="Open", default=100.0, min=0.0, max=100.0, precision=0, subtype="PERCENTAGE", update=_look_in_drawn,
                        description="How far the ground is open now. In a film a step Cut the ground opens and shuts it")
    digger: PointerProperty(type=bpy.types.Object)                     # None: the first part ticked in Live ground
    part: PointerProperty(type=bpy.types.Object)                       # what the opening travels with; None: its machine
    where: EnumProperty(name="Along", default="WAY", update=_look_in_changed,
                        items=[("WAY", "The machine's way", "The cut follows the way the machine goes, also round a bend", 0),
                               ("LINE", "A line", "A straight line between two places you type", 1)],
                        description="Where the ground is cut")
    start: FloatVectorProperty(name="From", size=2, default=(-5.0, 0.0), subtype="XYZ", unit="LENGTH", update=_look_in_changed,
                               description="Where the line starts, seen from above")
    end: FloatVectorProperty(name="To", size=2, default=(5.0, 0.0), subtype="XYZ", unit="LENGTH", update=_look_in_changed,
                             description="Where the line ends, seen from above")
    other_way: BoolProperty(name="The other way round", default=False, update=_look_in_changed,
                            description="For a machine that stands still: its front is on the other side")
    side: EnumProperty(name="Seen from", default="AUTO", update=_look_in_changed,
                       items=[("AUTO", "The camera", "The side the camera is on now", 0),
                              ("LEFT", "Left", "From the left of the way it goes", 1),
                              ("RIGHT", "Right", "From the right of the way it goes", 2)],
                       description="From which side one looks into the ground")
    beside: EnumProperty(name="Cut", default="AUTO", update=_look_in_drawn,
                         items=[("AUTO", "Behind everything", "The face stands behind the digging part and the cables: they are "
                                                              "seen whole", 0),
                                ("TYPED", "At a distance", "The face stands where you say, also right through a part's slot", 1)],
                         description="How far beside the machine the ground is cut")
    beside_at: FloatProperty(name="Behind the middle", default=0.5, soft_min=-5.0, soft_max=10.0, subtype="DISTANCE",
                             unit="LENGTH", step=5, precision=2, update=_look_in_drawn,
                             description="How far behind the middle of the slot the face stands, as you look at it. Below 0: in "
                                         "front of it")
    window: EnumProperty(name="Opening", default="TRAVELS", update=_look_in_changed,
                         items=[("TRAVELS", "Goes along", "The opening travels with the machine", 0),
                                ("STAYS", "Stays", "The opening stays where the machine digs deepest", 1),
                                ("WHOLE", "The whole way", "Open from one end to the other", 2)],
                         description="Which part of the way is open")
    length: FloatProperty(name="Length", default=12.0, min=0.2, soft_max=100.0, max=5000.0, subtype="DISTANCE", unit="LENGTH",
                          step=50, precision=1, update=_look_in_changed, description="How long the opening is, along the way")
    shift: FloatProperty(name="Ahead", default=0.7, soft_min=-20.0, soft_max=20.0, subtype="DISTANCE", unit="LENGTH", step=20,
                         precision=1, update=_look_in_changed,
                         description="How far the opening goes on ahead of the digging part; the rest of it lies behind. Below 0: "
                                     "it ends before the part. Without a digging part: how far its middle is moved")
    front: EnumProperty(name="In front", default="AUTO", update=_look_in_drawn,
                        items=[("AUTO", "Fits the camera", "A pit as wide as the camera needs to look down to the slot; seen "
                                                           "from low down, or under water, everything in front is taken away", 0),
                               ("PIT", "A pit", "A pit as wide as you say", 1),
                               ("AWAY", "Taken away", "All ground and water in front of the face is taken away", 2)],
                        description="What happens to the ground between the face and you")
    wide: FloatProperty(name="Width", default=4.0, min=0.1, soft_max=50.0, max=1000.0, subtype="DISTANCE", unit="LENGTH", step=20,
                        precision=1, update=_look_in_drawn, description="How wide the pit is, from the face towards you")
    deep_on: BoolProperty(name="Own depth", default=False, update=_look_in_drawn,
                          description="Types how deep the opening goes. Without it: a little deeper than the slot")
    deep: FloatProperty(name="Depth", default=3.0, min=0.1, soft_max=20.0, max=500.0, subtype="DISTANCE", unit="LENGTH", step=10,
                        precision=2, update=_look_in_drawn, description="How deep the opening goes under the ground")
    slot: EnumProperty(name="Slot", default="DUG", update=_look_in_changed,
                       items=[("DUG", "By the digging part", "As deep as the digging part goes in the film, filled again behind "
                                                             "it with mixed soil", 0),
                              ("TYPED", "Typed", "A slot as deep and wide as you say: also without live ground", 1),
                              ("NONE", "None", "Only the layers", 2)],
                       description="The slot that is seen in the face, in another shade than the ground beside it")
    slot_deep: FloatProperty(name="Slot depth", default=1.5, min=0.0, soft_max=10.0, max=200.0, subtype="DISTANCE", unit="LENGTH",
                             step=10, precision=2, update=_look_in_changed, description="How deep the slot goes under the ground")
    slot_wide: FloatProperty(name="Slot width", default=0.4, min=0.02, soft_max=5.0, max=100.0, subtype="DISTANCE", unit="LENGTH",
                             step=5, precision=2, update=_look_in_changed, description="How wide the slot is")
    layers: CollectionProperty(type=FRGroundLayer)                     # empty: core/ground_cut.LAYERS
    layers_index: IntProperty(name="Layer", default=0,
                              description="Click a layer to see its settings below")
    borders: EnumProperty(name="Borders", default="WAVY", update=_look_in_drawn,
                          items=[("STRAIGHT", "Straight", "Dead level, as in a drawing", 1),
                                 ("WAVY", "Slightly wavy", "A little up and down, as sand and clay settle", 0),
                                 ("UNEVEN", "Uneven", "Far up and down, with frayed edges", 2)],
                          description="How the borders between the layers run")
    water_on: BoolProperty(name="Groundwater", default=False, update=_look_in_drawn,
                           description="Draws the groundwater's line in the face. Below it the ground is dark and wet")
    water: FloatProperty(name="Groundwater at", default=1.0, min=0.0, soft_max=20.0, max=500.0, subtype="DISTANCE", unit="LENGTH",
                         step=10, precision=2, update=_look_in_drawn, description="How deep under the ground the groundwater stands")
    staff: BoolProperty(name="Depth scale", default=True, update=_look_in_drawn,
                        description="A staff with the depth under the ground, in your units")
    staff_at: FloatProperty(name="Scale at", default=12.0, min=0.0, max=100.0, precision=0, subtype="PERCENTAGE",
                            update=_marks_moved, description="How far from its end of the opening the scale stands")
    mark: BoolProperty(name="Depth line", default=True, update=_look_in_drawn,
                       description="From the old ground to the cable's top or the slot's bottom. Its number "
                                   "follows the depth while the film runs")
    mark_at: FloatProperty(name="Line at", default=54.0, min=0.0, max=100.0, precision=0, subtype="PERCENTAGE",
                           update=_marks_moved, description="Where the depth line stands along the opening, from the scale's end")
    mark_part: PointerProperty(type=bpy.types.Object)                  # what the depth line goes down to; None: the slot's bottom
    mark_text: StringProperty(name="Words", default="", update=_look_in_drawn,
                              description="Words in front of the number, for example Cable")
    mark_size: FloatProperty(name="Text size", default=100.0, min=20.0, max=500.0, precision=0, subtype="PERCENTAGE",
                             update=_look_in_drawn, description="How large the names and numbers are drawn")
    names: BoolProperty(name="Names", default=True, update=_look_in_drawn,
                        description="Shows the layers as a strip beside the scale, with their names")
    thicks: BoolProperty(name="Thickness", default=False, update=_look_in_drawn,
                         description="Writes how thick every layer is. The last one goes on downwards and has no number")
    water_mark: BoolProperty(name="Groundwater's name", default=True, update=_look_in_drawn,
                             description="Writes Groundwater at its line, with the sign used on drawings")
    mark_side: EnumProperty(name="Side", default="LEFT", update=_look_in_drawn,
                            items=[("LEFT", "Left", "The scale and the names stand on the left of the picture", 0),
                                   ("RIGHT", "Right", "The scale and the names stand on the right of the picture", 1)],
                            description="On which side of the picture the scale and the names stand")
    text_colour: FloatVectorProperty(name="Text", subtype="COLOR", size=3, min=0.0, max=1.0, default=GM.WHITE,
                                     update=_look_in_drawn, description="The colour of the names and numbers")
    line_colour: FloatVectorProperty(name="Lines", subtype="COLOR", size=3, min=0.0, max=1.0, default=GM.WHITE,
                                     update=_look_in_drawn, description="The colour of the lines and the scale")
    plate_colour: FloatVectorProperty(name="Behind", subtype="COLOR", size=3, min=0.0, max=1.0, default=GM.NIGHT,
                                      update=_look_in_drawn, description="The colour behind the text and round the lines")
    line_thick: FloatProperty(name="Line thickness", default=100.0, min=20.0, max=500.0, precision=0, subtype="PERCENTAGE",
                              update=_look_in_drawn, description="How thick the lines are drawn")
    plate: EnumProperty(name="Behind the text", default="PLATE", update=_look_in_drawn,
                        items=[("PLATE", "A plate", "A plate in one colour: always easy to read", 0),
                               ("OUTLINE", "An edge", "Only a thin edge round the letters: you see more of the ground", 1),
                               ("NONE", "Nothing", "Only the letters. Check that you can read them on every layer", 2)],
                        description="What stands behind the names and numbers")
    bold: BoolProperty(name="Bold text", default=False, update=_look_in_drawn, description="Draws the letters thicker")
    brand: BoolProperty(name="Colours and font of my brand kit", default=True, update=_look_in_drawn,
                        description="Takes the colours and the font from your brand kit (6 Animation > Finishing > Brand kit). When "
                                    "the kit changes, the marks change with it")
    staff_look: EnumProperty(name="Scale as", default="BLOCKS", update=_look_in_drawn,
                             items=[("BLOCKS", "A staff", "Light and dark blocks, as a surveyor's staff", 0),
                                    ("LINE", "A line", "A thin line with small strokes", 1)],
                             description="How the scale is drawn")


units_fields.twins(FRGroundLayer, "distance", "m", "thick")
units_fields.twins(FRGroundCut, "distance", "m", "beside_at", "length", "shift", "wide", "deep", "slot_deep", "slot_wide", "water")

_FROM = props._raw_value("ground_from", 0.0, 0.0, 100.0, props._anim_block_timing)
_TO = props._raw_value("ground_to", 100.0, 0.0, 100.0, props._anim_block_timing)

SCENE_PROPS = {"ground_cut": PointerProperty(type=FRGroundCut)}
STEP_PROPS = {
    "ground_from": FloatProperty(name="From", subtype="PERCENTAGE", default=0.0, min=0.0, max=100.0, precision=0, get=_FROM[0],
                                 set=_FROM[1], description="How far the ground is open when the step starts. 0 %: shut, 100 %: as long "
                                                           "and wide as you chose in Look into the ground"),
    "ground_to": FloatProperty(name="To", subtype="PERCENTAGE", default=100.0, min=0.0, max=100.0, precision=0, get=_TO[0],
                               set=_TO[1], description="How far the ground is open when the step ends. 0 %: shut again"),
}
