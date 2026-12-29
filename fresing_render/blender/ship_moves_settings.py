"""The choices of big ships that do something (task 0890f): ``scene.fresing.big_ships`` and a Ship step's own settings, found by name
(``module_props.py``). What they do: ``ship_moves.py``, ``steps/ship.py``."""

import bpy
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty


def _renamed(self, _context):
    from . import ship_moves
    ship_moves.renamed(self)


SIDES = [("AUTO", "The free side", "From the side nearest to where the load lies whose way over the deck is free", 0),
         ("PORT", "Port", "Over her left side", 1),
         ("STARBOARD", "Starboard", "Over her right side", 2),
         ("ASTERN", "Astern", "Over her stern, between the towers", 3)]


class FRBigShip(bpy.types.PropertyGroup):
    """Task 0890f: a ship that sinks and rises, takes a load, moves her parts (``blender/ship_moves.py``)."""
    name: StringProperty(name="Name", update=_renamed)
    name_was: StringProperty(default="")                   # the name her steps know (a typed name is passed on to them)
    top: PointerProperty(type=bpy.types.Object)
    load: PointerProperty(name="Load", type=bpy.types.Object, description="What she carries: any model of yours, a prop or another ship. Put it where it should stand on her "
                                                                         "deck, or on the water beside her")
    load_draught: FloatProperty(name="Lies deep", default=0.0, min=0.0, max=40.0, unit="LENGTH", precision=2,
                                description="How deep the load lies in the water while it floats. 0: worked out – a ship of the app by her own draught, anything else about a third of its height")
    side: EnumProperty(name="Comes in over", items=SIDES, default="AUTO", description="Which side of her the load comes in over. Her house and towers must leave the way free")
    crib: FloatProperty(name="Cribbing", default=.6, min=0.0, max=3.0, unit="LENGTH", precision=2, description="How high the timber blocks under the load are. 0: none, the load stands on her deck")
    tugs: IntProperty(name="Tugs", default=4, min=0, max=6, description="How many tugs bring the load in: half of them ahead on a line, the others behind it, holding back")
    dip: FloatProperty(name="Stern first", default=.5, min=0.0, max=3.0, precision=2, description="Degrees she leans while her deck goes through the water, so that it runs on and off over the stern. "
                                                                                                "0: the whole deck goes under at once")
    waves: FloatProperty(name="Moves on the waves", default=100.0, min=0.0, max=200.0, precision=0, subtype="PERCENTAGE",
                         description="How much she and the load move on the waves of the sea of this project. 0: she lies still")
    bed: FloatProperty(name="Water depth", default=0.0, min=0.0, max=500.0, unit="LENGTH", precision=1, description="How deep the water is where her legs go down. 0: the depth of the sea of this project, "
                                                                                                             "or 35 m without one")
    gangway_to: PointerProperty(name="Gangway to", type=bpy.types.Object, description="Where the gangway's tip goes and stays while she moves: pick an empty or a small thing on the platform")
    water: BoolProperty(name="Water on the deck", default=True, description="As the deck comes up, water stands on it, runs over the edges and leaves the steel wet. Off: the sea only")


DOES = [("SINK", "Goes deeper or comes up", "She takes ballast in or pumps it out, and leans when asked. A load whose keel meets what stands under it is lifted and rides along; "
                                           "a load the water reaches floats off", 0),
        ("IN", "The load comes in", "Tugs bring the load over her deck. She must lie deep enough", 1),
        ("OUT", "The load goes away", "Tugs take the load off her deck. She must lie deep enough", 2),
        ("PART", "A part moves", "Her ramp, a crane, the hatches, the dredge pipe or another part goes to work or back", 3),
        ("JACK", "Goes up on her legs", "Her legs go down to the seabed and lift her hull out of the water. 0 m: she comes down and floats again", 4),
        ("REACH", "The gangway reaches out", "Her gangway turns and slides out until its tip is where it should be, and holds it there while she moves on the waves", 5),
        ("LET_GO", "The gangway lets go", "The gangway comes back to its rest", 6)]

SCENE_PROPS = {"big_ships": CollectionProperty(type=FRBigShip),
               "big_ships_index": IntProperty(name="Ship", description="The ship whose settings show below the list")}

STEP_PROPS = {
    "ship_of": StringProperty(name="Ship", description="Which big ship this step moves"),
    "ship_does": EnumProperty(name="What", items=DOES, default="SINK", description="What she does in this step"),
    "ship_down": FloatProperty(name="Deeper", default=0.0, min=-20.0, max=60.0, unit="LENGTH", precision=2, step=10,
                               description="How many metres deeper than afloat she lies at the end. 0: she floats as she was put down"),
    "ship_trim": FloatProperty(name="Bow up", default=0.0, min=-10.0, max=10.0, precision=2, description="Degrees she leans lengthwise at the end: above 0 her bow is up"),
    "ship_heel": FloatProperty(name="Port side up", default=0.0, min=-15.0, max=15.0, precision=2, description="Degrees she leans sideways at the end: above 0 her left side is up"),
    "ship_part": StringProperty(name="Part", description="Which of her parts moves"),
    "ship_share": FloatProperty(name="To", default=100.0, min=0.0, max=100.0, precision=0, subtype="PERCENTAGE",
                                description="How far the part goes: 0 = stowed, 100 = at work (a ramp on the quay, a crane's boom up, the hatches open, the pipe on the seabed)"),
    "ship_shut": BoolProperty(name="Starts stowed", default=False, description="The film starts with this part stowed, also when it lies at work in the project"),
    "ship_turn": FloatProperty(name="Turned", default=0.0, min=-180.0, max=180.0, precision=1, description="Degrees a crane is turned round at the end"),
    "ship_air": FloatProperty(name="Out of the water", default=8.0, min=0.0, max=60.0, unit="LENGTH", precision=1, description="How far her hull is lifted on her legs. 0: she floats again and the legs come up"),
}
