"""The choices of modular transporters that drive (task 0889c): ``scene.fresing.transporters`` and a Bed step's own settings, found by name
(``module_props.py``). What they do: ``transporter.py``, ``steps/bed.py``."""

import bpy
from bpy.props import CollectionProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty

from . import props


def _stands(self, _context):
    """Another height or lean: it stands so at once (a built animation keeps its own)."""
    from . import transporter
    scene = self.id_data
    if isinstance(scene, bpy.types.Scene):
        transporter.stand(scene, self)


def _renamed(self, _context):
    from . import transporter
    transporter.renamed(self)


_HEIGHT = props._raw_value("height", 1.5, .5, 3.0, _stands)
_LONG = props._raw_value("lean_long", 0.0, -8.0, 8.0, _stands)
_SIDE = props._raw_value("lean_side", 0.0, -8.0, 8.0, _stands)
_MAY = props._raw_value("may_lean", 0.0, 0.0, 8.0, _stands)


class FRTransporterLoad(bpy.types.PropertyGroup):
    """Task 0889c: a thing a transporter carries."""
    thing: PointerProperty(type=bpy.types.Object)


class FRTransporter(bpy.types.PropertyGroup):
    """Task 0889c: a modular transporter that drives, steers, lifts and levels (``blender/transporter.py``)."""
    name: StringProperty(name="Name", update=_renamed)
    name_was: StringProperty(default="")                   # the name its Bed steps know (a typed name is passed on to them)
    top: PointerProperty(type=bpy.types.Object)
    height: FloatProperty(name="Bed height", default=1.5, min=.5, max=3.0, unit="LENGTH", precision=3, step=1, get=_HEIGHT[0], set=_HEIGHT[1],
                          description="How high the bed's top stands above the ground. It moves up and down within the stroke of its wheels; a Bed step does it in the film")
    lean_long: FloatProperty(name="Front up", default=0.0, min=-8.0, max=8.0, precision=2, get=_LONG[0], set=_LONG[1],
                             description="Leans the bed lengthwise, in degrees: above 0 its front is up. The arms do it, so only as far as their stroke goes")
    lean_side: FloatProperty(name="Left up", default=0.0, min=-8.0, max=8.0, precision=2, get=_SIDE[0], set=_SIDE[1],
                             description="Leans the bed sideways, in degrees: above 0 its left side is up")
    may_lean: FloatProperty(name="May lean", default=0.0, min=0.0, max=8.0, precision=1, get=_MAY[0], set=_MAY[1],
                            description="How many degrees the bed may lean when the ground asks for more than the wheels' stroke. 0 keeps the load level: wheels that "
                                        "cannot reach the ground then hang, and it says where")
    loads: CollectionProperty(type=FRTransporterLoad)
    load_t: FloatProperty(name="Weight", default=0.0, min=0.0, max=50000.0, precision=1, step=100,
                          description="What the load weighs in all, in tonnes. 0: it is estimated from the shapes and their materials. The heavier it is, the slower the transporter drives")
    load_about: FloatProperty(options={"HIDDEN"})                    # tonnes, estimated from the shapes (transporter_load.weigh)
    with_: StringProperty(name="Goes along with", description="Two transporters under one long load: this one stands behind the other and keeps its distance. Going back it "
                                                              "leads. Leave it empty for one that goes its own way")
    ship: PointerProperty(name="Ship", type=bpy.types.Object, description="A ship or barge it drives onto. Pick it to let it go down a little as the wheels come on")
    ship_gives: FloatProperty(name="Goes down", default=0.0, min=0.0, max=2.0, unit="LENGTH", precision=3,
                              description="How far the ship goes down with the whole transporter on it. 0: its ballast keeps it where it is")
    ramp: PointerProperty(name="Ramp", type=bpy.types.Object, description="The ramp from the quay to the ship: its far end goes up and down with the deck")


BED_LOADS = [("KEEP", "Only the bed moves", "What lies on it stays on it", 0),
             ("TAKE", "Takes the load", "The bed comes up under the load and lifts it off its stands; from then on it rides along", 1),
             ("LEAVE", "Sets the load down", "The load stands on what is under it, the bed goes on down until it is free", 2)]

SCENE_PROPS = {"transporters": CollectionProperty(type=FRTransporter),
               "transporters_index": IntProperty(name="Transporter", description="The modular transporter whose settings show below the list")}

STEP_PROPS = {
    "bed_of": StringProperty(name="Transporter", description="Which modular transporter this step moves"),
    "bed_height": FloatProperty(name="Bed height", default=1.5, min=.5, max=3.0, unit="LENGTH", precision=3, step=1, description="The height its bed goes to, above the ground"),
    "bed_long": FloatProperty(name="Front up", default=0.0, min=-8.0, max=8.0, precision=2, description="Degrees the bed leans lengthwise at the end: above 0 its front is up"),
    "bed_side": FloatProperty(name="Left up", default=0.0, min=-8.0, max=8.0, precision=2, description="Degrees the bed leans sideways at the end: above 0 its left side is up"),
    "bed_load": EnumProperty(name="Load", items=BED_LOADS, default="KEEP", description="What happens to the load while the bed moves"),
}
