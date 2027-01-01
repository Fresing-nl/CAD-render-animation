"""Moving water's settings in the project (task 0862b): ``scene.fresing.moving_water``, found by name
(``module_props.py``). What they do: ``moving_water.py``."""

import bpy
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, FloatProperty, PointerProperty, StringProperty

from . import props


def _moving_water_changed(self, context):
    """Task 0862b: another fineness, reach or amount of foam – the water is looked at again a moment later."""
    from . import moving_water
    scene = self.id_data
    if isinstance(scene, bpy.types.Scene):
        moving_water.soon(scene)


_MW_CELLS = props._raw_value("cells", 0, after=_moving_water_changed, kind=int)
_MW_DOWN = props._raw_value("down", 0, after=_moving_water_changed, kind=int)
_MW_FOAM = props._raw_value("foam", 1.0, 0.0, 2.0, _moving_water_changed)


def _moving_water_look(self, context):
    """Task 0862c: only what is drawn changes, not the water."""
    from . import moving_water
    if isinstance(self.id_data, bpy.types.Scene):
        moving_water.look_again(self.id_data)


_MW_TRACES = props._raw_value("traces", True, after=_moving_water_look, kind=bool)


def _moving_water_seen(self, context):
    """Task 0862c: only a picture over the 3D view."""
    from . import moving_water
    moving_water._redraw()


_MW_SEEN = props._raw_value("seen", False, after=_moving_water_seen, kind=bool)


def _moving_water_body(self, context):
    """Task 0862e: another shape for the water."""
    from . import moving_water
    if isinstance(self.id_data, bpy.types.Scene):
        moving_water.soon(self.id_data, 0.0)


_MW_BODY = props._raw_value("body", 0, after=_moving_water_body, kind=int)


class FRMovingWaterPart(bpy.types.PropertyGroup):
    """Task 0862b: a part, sub-assembly or prop with the tick "Moves the water"."""
    part: PointerProperty(type=bpy.types.Object)
    body: EnumProperty(name="Counts as", default="AUTO", get=_MW_BODY[0], set=_MW_BODY[1],
                       items=[("AUTO", "By itself", "A vessel, a boat of the app and what a drive keeps level count as one hull. "
                                                    "Everything else moves the water part by part", 0),
                              ("PARTS", "Part by part", "Every part moves the water by its own shape", 1),
                              ("HULL", "One hull", "All its parts together are one closed hull: water never stands in an open "
                                                   "barge. Cargo on deck and cranes do not count", 2)],
                       description="How the water sees this: part by part, or as the closed hull of a ship, barge or boat")


class FRMovingWater(bpy.types.PropertyGroup):
    """Task 0862b: water that moves round things (``blender/moving_water.py``): the user's choices; the water itself is
    worked out again."""
    parts: CollectionProperty(type=FRMovingWaterPart)
    cells: EnumProperty(name="Fineness", default="AUTO", get=_MW_CELLS[0], set=_MW_CELLS[1],
                        items=[("AUTO", "By itself", "5 cm on a graphics card, 10 cm on the processor, coarser for a very "
                                                     "large piece of water", 0),
                               ("CM10", "10 cm", "Quick, for large parts and long ways", 1),
                               ("CM5", "5 cm", "Finer waves and foam. Takes about five times as long as 10 cm", 2),
                               ("CM2", "2.5 cm", "For a close-up of a small part. Takes very long over a large piece of water",
                                3)],
                        description="How fine the moving water is worked out: the size of its cells")
    down: EnumProperty(name="Downstream", default="AUTO", get=_MW_DOWN[0], set=_MW_DOWN[1],
                       items=[("AUTO", "By itself", "About 8 m behind a small part, more behind a wide one", 0),
                              ("M5", "5 m", "A short piece behind the part: quick", 1),
                              ("M10", "10 m", "10 m of river behind the part", 2),
                              ("M20", "20 m", "A long wake. Takes longer to work out", 3)],
                       description="How far behind a part the river still moves differently. Further on it flows as before. "
                                   "In a pond or lake it changes nothing")
    foam: FloatProperty(name="Foam", default=1.0, min=0.0, max=2.0, subtype="FACTOR", precision=2, get=_MW_FOAM[0],
                        set=_MW_FOAM[1],
                        description="How much white water and how many drops there are where the water breaks: 0 is none, 1 as "
                                    "it comes, 2 is twice as much")
    traces: BoolProperty(name="Mud and wet parts", default=True, get=_MW_TRACES[0], set=_MW_TRACES[1],
                         description="A part that goes over a bed of soil, sand or mud stirs it up: brown water that clears "
                                     "downstream. A part that stood in the water stays dark and shiny up to there, and dries "
                                     "slowly")
    seen: BoolProperty(name="Show what the water sees", default=False, get=_MW_SEEN[0], set=_MW_SEEN[1],
                       description="Draws the shapes the water flows round over the 3D view, on the cells it is worked out in. "
                                   "Red is a wall, yellow is under water, blue is too thin and only slows the water. "
                                   "It is never in a picture or video")
    laid: StringProperty()                   # where the windows lay and what worked them out: a render takes the same


SCENE_PROPS = {"moving_water": PointerProperty(type=FRMovingWater)}
