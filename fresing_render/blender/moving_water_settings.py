"""Moving water's settings in the project (task 0862b): ``scene.fresing.moving_water``, found by name
(``module_props.py``). What they do: ``moving_water.py``."""

import bpy
from bpy.props import CollectionProperty, EnumProperty, FloatProperty, PointerProperty, StringProperty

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


class FRMovingWaterPart(bpy.types.PropertyGroup):
    """Task 0862b: a part, sub-assembly or prop with the tick "Moves the water"."""
    part: PointerProperty(type=bpy.types.Object)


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
    laid: StringProperty()                   # where the windows lay and what worked them out: a render takes the same


SCENE_PROPS = {"moving_water": PointerProperty(type=FRMovingWater)}
