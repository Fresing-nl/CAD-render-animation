"""The choices of "Carry my model" (task 0889d): ``scene.fresing.vehicle_support``. What they do: ``vehicle_supports.py``."""

import bpy
from bpy.props import EnumProperty, FloatProperty, IntProperty, PointerProperty

HOWS = [("auto", "By itself", "Chains from the bed's eyes to the load, wires as well for a tall one, straps over a tube", 0),
        ("chains", "Chains", "Chains with a red tensioner", 1), ("wires", "Wires", "Steel wires with a turnbuckle, higher up on the load", 2),
        ("straps", "Straps", "Woven straps over the load, where it is narrow enough", 3), ("none", "Nothing", "It lies loose", 4)]
STYLES = [("auto", "By itself", "Saddles for a tube, beams for everything else", 0), ("beams", "Beams across", "Steel beams across the bed with stools on them", 1),
          ("along", "Beams along and across", "Long beams first, so a short heavy load presses on many lines", 2),
          ("saddles", "Saddles", "For a tube that lies down: two curved plates with rubber", 3), ("cradles", "Cradles", "For a tube that lies down: timber wedges on both sides", 4)]


class FRVehicleSupport(bpy.types.PropertyGroup):
    """Task 0889d: how the next model is put on a heavy transporter."""
    tonnes: FloatProperty(name="Weight", default=0.0, min=0.0, max=20000.0, soft_max=2000.0, precision=1, step=100,
                          description="What the model weighs, in tonnes. 0: worked out from its shapes and materials. A hollow machine drawn solid comes out much too heavy: type its real weight")
    style: EnumProperty(name="On", items=STYLES, default="auto", description="What is built between the bed and the model")
    how: EnumProperty(name="Tied down with", items=HOWS, default="auto", description="How the model is tied down on the bed")
    top: EnumProperty(name="Under the load", items=[("timber", "Timber", "Hardwood on every stool", 0), ("rubber", "Rubber", "A rubber pad on every stool: for painted steel", 1)], default="timber",
                      description="What lies between the steel of a support and the model")
    colour: EnumProperty(name="Paint", items=[("blue", "Blue", "", 0), ("yellow", "Yellow", "", 1), ("grey", "Grey", "", 2), ("red", "Red", "", 3)], default="blue", description="The paint of the beams, stools and saddles")
    lines: IntProperty(name="Lines", default=0, min=0, max=100, description="How many axle lines the transporter gets. 0: enough for the weight and the length")
    trains: EnumProperty(name="Side by side", default="auto", items=[("auto", "By itself", "Enough for its width and height", 0), ("one", "One train", "", 1), ("two", "Two trains", "", 2),
                                                                      ("three", "Three trains", "", 3), ("four", "Four trains", "", 4)], description="How many rows of modules drive beside each other")
    higher: FloatProperty(name="Higher by", default=0.0, min=0.0, max=12.0, unit="LENGTH", precision=2, step=10,
                          description="Lifts the model this much above the lowest it can stand: the stools get longer, and from 2.6 m on they become jacking towers")


SCENE_PROPS = {"vehicle_support": PointerProperty(type=FRVehicleSupport)}
