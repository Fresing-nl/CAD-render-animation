"""The choices of "Carry my model" (task 0889d): ``scene.fresing.vehicle_support``. What they do: ``vehicle_supports.py``."""

import json
import math

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty

HOWS = [("auto", "By itself", "Chains from the bed's eyes to the load, wires as well for a tall one, straps over a tube", 0),
        ("chains", "Chains", "Chains with a red tensioner", 1), ("wires", "Wires", "Steel wires with a turnbuckle, higher up on the load", 2),
        ("straps", "Straps", "Woven straps over the load, where it is narrow enough", 3), ("none", "Nothing", "It lies loose", 4)]
STYLES = [("auto", "By itself", "Saddles for a tube, beams for everything else", 0), ("beams", "Beams across", "Steel beams across the bed with stools on them", 1),
          ("along", "Beams along and across", "Long beams first, so a short heavy load presses on many lines", 2),
          ("saddles", "Saddles", "For a tube that lies down: two curved plates with rubber", 3), ("cradles", "Cradles", "For a tube that lies down: timber wedges on both sides", 4)]


BODIES = [("steel", "Steel, painted", "Welded steel in the chosen paint", 0), ("bare", "Steel, bare", "Welded steel without paint", 1), ("galv", "Steel, galvanised", "Welded steel, dipped in zinc", 2),
          ("hard", "Hardwood", "Timbers of hardwood, laid crosswise", 3), ("soft", "Softwood", "Timbers of pine or spruce: cheap, and it carries half", 4), ("mats", "Timber mats", "Heavy tropical timber with rods through it, as crane mats", 5),
          ("blocks", "Stacked blocks", "An open crib: two blocks a layer, crosswise", 6), ("concrete", "Concrete blocks", "Cast blocks on each other", 7), ("rubber", "Rubber blocks", "Rubber with steel sheets between", 8)]


def _picked():
    """(scene, the supports' empty, the selected supports, the active one with what is stored on it) – nothing over the scene: panels read it at every draw."""
    from . import vehicle_supports as SU
    c = bpy.context
    act = getattr(c, "active_object", None)
    sel = [o for o in getattr(c, "selected_objects", []) if SU.PIECE in o and o.parent is not None and SU.TEXT in o.parent]
    if not sel:
        return c.scene, None, [], None, {}
    act = act if act in sel else sel[0]
    return c.scene, act.parent, [o for o in sel if o.parent == act.parent], act, json.loads(act[SU.PIECE])


def shown(q, ob, key) -> float:
    """What a size of a support is now, typed or by itself."""
    s = q["size"]
    if key == "x":
        from . import vehicle_supports as SU
        return ob.matrix_local.translation.x - SU.kept(ob.parent).get("mid", 0.0)
    if key == "y":
        return ob.matrix_local.translation.y + s.get("lean", 0.0)
    if key == "turn":
        return q.get("turn", 0.0)
    if key in q.get("set", {}):
        return float(q["set"][key])
    if q["kind"] == "stool" and key in ("wide", "long"):
        return s.get("dx", s["d"]) if key == "long" else s["d"]
    if key == "head":
        return 2 * s.get("pad", min(.55, .55 * s.get("r", 1) + .08)) if q["kind"] == "cradle" else s.get("head", s.get("d", .7))
    if key == "cap":
        from . import vehicle_supports as SU
        return SU.M.TOPS[s.get("top", "timber")].thick
    return float(s.get(key, 0.0))


def _get(key):
    def get(_self):
        _sc, _top, _obs, ob, q = _picked()
        return shown(q, ob, key) if ob is not None else 0.0
    return get


def _set(key):
    def put(_self, value):
        from . import vehicle_supports as SU
        scene, top, obs, _ob, _q = _picked()
        if obs:
            try:
                SU.set_one(scene, top, obs, **{key: value})
            except ValueError:
                pass                                                   # (its load or transporter is gone: the panel says so)
    return put


def _size(name, text, low=0.0, high=24.0):
    return dict(name=name, description=text, min=low, max=high, precision=3, step=1, unit="LENGTH", options={"SKIP_SAVE"})


class FRSupportNow(bpy.types.PropertyGroup):
    """Task 0889d: the support that is selected, as number fields. Nothing is kept here: every field reads and writes the support itself."""
    high: FloatProperty(get=_get("high"), set=_set("high"), **_size("Height", "How high this support is. One that does not reach the load may be made: a line says so. Automatic again gives it its own height back", .02, 15))
    long: FloatProperty(get=_get("long"), set=_set("long"), **_size("Length", "How long this support is: a beam along itself, a stool, saddle or cradle along the bed", .1))
    wide: FloatProperty(get=_get("wide"), set=_set("wide"), **_size("Width", "How wide this support is", .08, 12))
    head: FloatProperty(get=_get("head"), set=_set("head"), **_size("Size of the top", "The side of the top the load lies on; of a cradle, the length of its two pads", .08, 3))
    cap: FloatProperty(get=_get("cap"), set=_set("cap"), **_size("Top layer", "How thick the layer between the support and the load is", .005, .5))
    x: FloatProperty(get=_get("x"), set=_set("x"), **_size("Along the bed", "Where it stands along the bed, from its middle; the front is +. Its height follows", -100, 100))
    y: FloatProperty(get=_get("y"), set=_set("y"), **_size("Across the bed", "Where it stands across the bed, from its middle; the left side is +. Its height follows", -30, 30))
    turn: FloatProperty(name="Turned", description="How far it is turned, seen from above", get=_get("turn"), set=_set("turn"), min=-math.pi, max=math.pi, unit="ROTATION", precision=1, step=100, options={"SKIP_SAVE"})


class FRVehicleSupport(bpy.types.PropertyGroup):
    """Task 0889d: how the next model is put on a heavy transporter."""
    tonnes: FloatProperty(name="Weight", default=0.0, min=0.0, max=20000.0, soft_max=2000.0, precision=1, step=100,
                          description="What the model weighs, in tonnes. 0: worked out from its shapes and materials. A hollow machine drawn solid comes out much too heavy: type its real weight")
    style: EnumProperty(name="On", items=STYLES, default="auto", description="What is built between the bed and the model")
    how: EnumProperty(name="Tied down with", items=HOWS, default="auto", description="How the model is tied down on the bed")
    top: EnumProperty(name="Under the load", items=[("timber", "Timber", "Hardwood on every stool", 0), ("rubber", "Rubber", "A rubber pad on every stool: for painted steel", 1),
                                                      ("plywood", "Plywood", "Sheets of birch plywood", 2), ("felt", "Felt", "Thin felt: for a finished surface", 3), ("none", "Nothing", "The model stands on the support itself", 4)], default="timber",
                      description="What lies between the steel of a support and the model")
    body: EnumProperty(name="Supports of", items=BODIES, default="steel", description="What the supports are made of. One support can have a material of its own afterwards")
    colour: EnumProperty(name="Paint", items=[("blue", "Blue", "", 0), ("yellow", "Yellow", "", 1), ("grey", "Grey", "", 2), ("red", "Red", "", 3)], default="blue", description="The paint of the beams, stools and saddles")
    tags: BoolProperty(name="Tonnes in the view", default=True, description="Beside every support, how many tonnes stand on it; red where that is more than it may carry. Shown while the model or one of its supports is selected; never in a picture")
    now: PointerProperty(type=FRSupportNow)
    lines: IntProperty(name="Lines", default=0, min=0, max=100, description="How many axle lines the transporter gets. 0: enough for the weight and the length")
    trains: EnumProperty(name="Side by side", default="auto", items=[("auto", "By itself", "Enough for its width and height", 0), ("one", "One train", "", 1), ("two", "Two trains", "", 2),
                                                                      ("three", "Three trains", "", 3), ("four", "Four trains", "", 4)], description="How many rows of modules drive beside each other")
    higher: FloatProperty(name="Higher by", default=0.0, min=0.0, max=12.0, unit="LENGTH", precision=2, step=10,
                          description="Lifts the model this much above the lowest it can stand: the stools get longer, and from 2.6 m on they become jacking towers")


SCENE_PROPS = {"vehicle_support": PointerProperty(type=FRVehicleSupport)}
