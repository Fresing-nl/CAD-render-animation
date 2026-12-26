"""What parts carry (task 0898b): ``scene.fresing.carried`` and the settings of the steps Fill and Empty, found by name
(``module_props.py``). Only the user's choices: what lies in a bed is worked out again. What they do: ``carried.py``."""

from __future__ import annotations

import bpy
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty,
                       StringProperty)

from ..core import carried_marks
from . import props
from .props import _row_shows

# id: (the core's name, tooltip); the number is its place in ``core/carried.KINDS``
MATERIALS = (
    ("DRY_SAND", "Dry sand", "Runs easily, lies down in a gentle heap"),
    ("WET_SAND", "Wet sand", "Lies steep, slides out in lumps, a little stays behind"),
    ("CLAY", "Clay", "Heavy lumps that stick: some of it stays in the bucket"),
    ("GRAVEL", "Gravel", "Small stones that roll out quickly"),
    ("MUD", "Mud", "Flows out nearly flat"),
    ("RUBBLE", "Rubble", "Broken concrete and stone in big lumps"),
    ("GRAIN", "Grain", "Runs nearly like water and lies down in a flat heap"),
    ("WOOD_CHIPS", "Wood chips", "Light, lies steep, slides out in one go"),
    ("SNOW", "Snow", "White and light, breaks off in lumps"),
    ("RUBBISH", "Rubbish", "Mixed waste in big light pieces"),
    ("ASPHALT", "Asphalt", "Hot black asphalt, slides out as one mass"),
    ("CONCRETE", "Fresh concrete", "Wet and shining, flows down a chute, a film stays behind"),
    ("WATER", "Water", "Stays level when the part tips and runs over its lowest edge"),
)
NAME_OF = {i: n for i, n, _d in MATERIALS}
ID_OF = {n: i for i, n in NAME_OF.items()}
MATERIAL_ITEMS = [(i, n, d, k) for k, (i, n, d) in enumerate(MATERIALS)]
WHAT_TEXT = {
    "BED": "A tipper's bed, a skip, a trailer, a formwork: open above. It empties when it tips or a flap opens",
    "BUCKET": "An excavator's or a loader's bucket: it empties when it turns over",
    "GRAB": "Two shells that open below",
    "HOPPER": "Open above, a hole with a slide below",
    "DRUM": "A mixer's drum: turning one way it mixes, the other way it empties",
    "TANK": "Closed all round",
}


def _changed(self, context):
    from . import carried
    scene = self.id_data
    if isinstance(scene, bpy.types.Scene):
        carried.changed(scene)


def _digs_changed(self, context):
    from . import carried
    if isinstance(self.id_data, bpy.types.Scene):
        carried.digs_changed(self.id_data, self)


def _raw(name, default, lo=None, hi=None, after=_changed, kind=float):
    get, set_ = props._raw_value(name, default, lo, hi, after, kind)
    return {"get": get, "set": set_}


class FRCarrier(bpy.types.PropertyGroup):
    """A part (or sub-assembly) that carries material."""
    part: PointerProperty(type=bpy.types.Object)
    uid: StringProperty()                                # the steps name it by this
    what: EnumProperty(name="It is a", default="BED", update=_changed,
                       items=[(k, v[0], WHAT_TEXT[k], n) for n, (k, v) in enumerate(carried_marks.KINDS.items())],
                       description="What the part is: it tells how it is filled and how it empties")
    kind: EnumProperty(name="Material", default="WET_SAND", items=MATERIAL_ITEMS, update=_changed,
                       description="What lies in it at the start. What is poured on top of it, or dug, counts as what there is most of")
    full: FloatProperty(name="Full", default=100.0, min=0.0, max=100.0, precision=0, subtype="PERCENTAGE",
                        **_raw("full", 100.0, 0.0, 100.0),
                        description="How full it is at the start. 100 % is heaped up, as much as stays on it; water: up to the edge")
    digs: BoolProperty(name="Digs", default=False, update=_digs_changed,
                       description="It takes soil out of the live ground where it cuts mouth first, and carries it away. The part "
                                   "is ticked in Live ground as well")
    digs_ticked: BoolProperty()                          # "Digs" ticked it in the live ground too: that goes with it
    gate: PointerProperty(type=bpy.types.Object)         # the part that shuts its opening
    opens: EnumProperty(name="Opens", default="AUTO", update=_changed,
                        items=[("AUTO", "Found by itself", "From how its joint lies", 0),
                               ("bottom", "Below first", "A tailgate that hangs from its upper edge, a slide that is pulled up", 1),
                               ("top", "Above first", "A side board that is let down", 2),
                               ("side", "Sideways", "Doors", 3)],
                        description="Where the flap opens first: there the material runs out")
    turns: EnumProperty(name="Empties", default="PLUS", update=_changed,
                        items=[("PLUS", "Turning forward", "It empties while its joint's value goes up, and mixes when it goes down", 0),
                               ("MINUS", "Turning back", "It empties while its joint's value goes down, and mixes when it goes up", 1)],
                        description="Which way the drum turns when it empties")


class FRCarried(bpy.types.PropertyGroup):
    """Task 0898b: material in beds, buckets, hoppers, drums and tanks. The material itself is never stored."""
    parts: CollectionProperty(type=FRCarrier)
    parts_index: IntProperty(name="Part that carries material", default=0, **_row_shows("carried", "parts_index"),
                             description="Click a part to see its settings below")
    show: BoolProperty(name="Show the material", default=True, update=_changed,
                       description="Shows what the parts carry, in the view and in renders. Off: they are empty, your choices stay")
    level: FloatProperty(name="Height of the floor", default=0.0, subtype="DISTANCE", unit="LENGTH", step=5, precision=3,
                         update=_changed,
                         description="Where material lands when there is no live ground, terrain or floor. It was measured under "
                                     "the machine; the button beside it measures it again")


SCENE_PROPS = {"carried": PointerProperty(type=FRCarried)}


def _step_changed(self, context):
    from . import animation
    animation.timing_changed(getattr(context, "scene", None), self)


def _carrier_items(self, context):
    from . import carried
    return carried.step_items(self.id_data)


def _carrier_get(self) -> int:
    from . import carried
    return carried.step_index(self.id_data, self.carry_uid)


def _carrier_set(self, value) -> None:
    from . import carried
    self["carry_uid"] = carried.step_uid(self.id_data, value)
    _step_changed(self, bpy.context)


STEP_PROPS = {
    "carry_uid": StringProperty(),
    "carry_part": EnumProperty(name="Part", items=_carrier_items, get=_carrier_get, set=_carrier_set, options={"SKIP_SAVE"},
                               description="Which of the parts in 4 Motion > Carries material"),
    "carry_kind": EnumProperty(name="Material", default="WET_SAND", items=MATERIAL_ITEMS, update=_step_changed,
                               description="What is put in"),
    "carry_much": FloatProperty(name="How much", default=100.0, min=1.0, max=200.0, precision=0, subtype="PERCENTAGE",
                                update=_step_changed,
                                description="How much goes in or comes out during the step. 100 % is what fits in it, heaped up; what "
                                            "is too much runs over. A lid that no joint moves is opened instead: what runs out, runs out"),
    "carry_way": EnumProperty(name="Comes", default="ABOVE", update=_step_changed,
                              items=[("ABOVE", "From above", "It falls into it, as from a belt or a silo", 0),
                                     ("IN", "By itself", "It rises in it and nothing falls, as from a hose at the bottom", 1)],
                              description="How the material comes into the part"),
}
