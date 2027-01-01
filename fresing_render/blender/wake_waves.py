"""Her waves as real height in the sea's mesh (task 0838d, round 2): the ridges that run out to both sides behind a boat, the
bow's and the stern's waves of a ship.

The Geometry Nodes modifier ``MOD`` on the sea, after its own waves and before "Fast boat": the faces her waves pass over are
cut finer and lifted by ``wake.kelvin_nodes``' ``height`` – the very nodes whose slopes the water is shaded with, so light and
shape agree. Where she passed comes from the same closed form (the live speed, a driver) or the same pictures of the film's
map as the water's (``wake.straight_nodes`` / ``map_nodes``). Far from the camera the sea's faces are longer than a wave:
there the height goes to nothing and the shading alone draws it on.

``sync`` puts it on, brings its numbers up to date or takes it off (``wake.sync``, a build); nothing runs in Python while
playing or rendering, scripts may be off."""

from __future__ import annotations

import bpy

from ..core import sea_order
from ..core import vessel_work as VW
from ..core import wake as W
from . import wake

MOD = "Wake waves"
VERSION = 6
CUT = 2                              # how often a face is cut in two each way, in a render. In the 3D view none is: the cutting
#                                      alone took 100 ms a frame while playing, and the shading draws the waves' fine shape
FACES = 6.0                          # so many faces a wave at least; half as many: no height at all
FAR = (3, 4, 5)                      # … and how often farther out, where the sea's own faces are many waves long (18 m two hundred
#                                      metres behind a boat whose ridges are 6 m wide): each up to 4 faces a wave
FAR_WAVE = 5.0                       # m: shorter waves are too low to be seen there (a towed barge's: 5 cm)
SLOW = 0.8                           # m/s: below it her waves are ripples of some cm; the sea stays as it is
FIXED = ("Middle X", "Middle Y", "Sign", "Half length", "Half beam", "Current ahead", "Current to port", "Still trail")
LIVE = {"straight": (VW.PREFIX + "ahead",), "map": tuple(wake.PREFIX + n for n in wake.KEYED)}


class _Geo:
    """``surroundings._NB`` in the sea's mesh: the scene's numbers are the modifier's own inputs, a picture has its geometry
    node."""

    def __new__(cls, nt, channels: dict):
        from . import surroundings as S
        b = S._NB(nt)
        b.channels = channels

        def picture(img, uv):
            n = b.new("GeometryNodeImageTexture", interpolation="Closest", extension="EXTEND")
            n.inputs["Image"].default_value = img
            b.put(n.inputs["Vector"], uv)
            return n.outputs["Color"], n.outputs["Alpha"]
        b.picture = picture
        return b


def _tree(kind: str, m: dict | None = None) -> bpy.types.NodeTree:
    ng = next((g for g in bpy.data.node_groups if g.library is None and g.get("fr_waves_tree") == kind), None)
    if ng is not None and ng.get("fr_waves_v") == VERSION and m is None:
        return ng
    names = FIXED + LIVE[kind]
    if ng is None:
        ng = bpy.data.node_groups.new(f"FR wake waves {kind}", "GeometryNodeTree")
        ng["fr_waves_tree"] = kind
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        for n in names:
            ng.interface.new_socket(n, in_out="INPUT", socket_type="NodeSocketFloat")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ng.nodes.clear()
    _write(ng, names, m)
    ng["fr_waves_v"] = VERSION
    return ng


def _write(ng, names, m) -> None:
    from . import surroundings as S
    g = S._NB(ng).new("NodeGroupInput").outputs
    b = _Geo(ng, {n: g[k + 1] for k, n in enumerate(names)})
    o = b.new("NodeGroupOutput")
    at = b.sep(b.new("GeometryNodeInputPosition").outputs[0])
    ins = {n: g[k + 1] for k, n in enumerate(FIXED)}
    ins.update({"X": at["X"], "Y": at["Y"], "Time": 0.0, "Distance": 0.0, "Foam fade": 4.0})
    length = b.math("MULTIPLY", ins["Half length"], 2.0)
    hull = {"hb": ins["Half beam"], "length": length, "fr": b.math("INVERSE_SQRT", b.math("MULTIPLY", length, W.G))}
    layers, place, knots = wake.straight_nodes(b, ins, hull) if m is None else wake.map_nodes(b, ins, hull, m)
    w = wake.reached(b, layers)
    variable = m and m.get("variable")
    attached = b.math("ADD", w["xs"], w["lead"])
    xb, born, h = wake.travel_nodes(b, w, knots, hull, variable)
    # how long the waves are that count: the ones at the wedge's rim, of a fast boat those in its narrow V
    U = b.math("MAXIMUM", w["U"], 0.3)
    fr = b.math("MULTIPLY", U, hull["fr"])
    narrow, tp = wake._up(b, fr, *W.FAST), wake._angle(b, fr)
    q = b.math("SQRT", b.math("MAXIMUM", b.math("MULTIPLY_ADD", b.math("MULTIPLY", tp, tp), -8.0, 1.0), 0.0))
    td = b.math("DIVIDE", b.math("ADD", q, 1.0), b.math("MULTIPLY", tp, 4.0))
    td = wake._lerp(b, td, b.math("DIVIDE", 1.0 / W.RIDGE, tp), narrow)
    lam = b.math("DIVIDE", b.math("MULTIPLY", b.math("MULTIPLY", U, U), 6.2831853 / W.G),
                 b.math("MULTIPLY_ADD", b.math("MULTIPLY", td, td), wake._lerp(b, 0.5, 1.0, narrow), 1.0))
    # the faces to lift: small enough to carry a wave once they are cut, near her way
    view = b.new("GeometryNodeIsViewport").outputs[0]
    size = b.math("SQRT", b.new("GeometryNodeInputMeshFaceArea").outputs[0])
    can = b.math("MULTIPLY", lam, b.math("MULTIPLY_ADD", view, (1 - 2 ** CUT) / FACES, 2 ** CUT / FACES))
    share = b.math("DIVIDE", size, can)
    # (``last``: how large a face may be, in units of ``can``, that the finest cut still makes small enough)
    last = b.math("MULTIPLY_ADD", b.math("MULTIPLY", b.math("GREATER_THAN", lam, FAR_WAVE), b.math("SUBTRACT", 1.0, view)),
                  2.0 ** (FAR[-1] - CUT) * FACES / 4.0 - 1.8, 1.8)
    carries = b.ramp(share, b.math("MULTIPLY", last, 0.55), last, 1.0, 0.0, smooth=True)
    ad = b.math("ABSOLUTE", w["d"])
    more = b.math("MULTIPLY", size, 2.0)
    open_ = b.math("MINIMUM", 0.36, b.math("MULTIPLY_ADD", b.math("SUBTRACT", 1.0, narrow), 1.0, b.math("MULTIPLY", tp, 2.4)))
    # (all the wave at a ship's bow, which stands wider than the wedge there: no face at the rim of the finer part is lifted, or
    # it opens a crack)
    side = b.math("MULTIPLY_ADD", b.math("MULTIPLY", ins["Half beam"], b.math("SUBTRACT", 1.0, narrow)), 1.0 + 3.0 * W.BOW[2], more)
    side = b.math("MULTIPLY_ADD", b.math("MAXIMUM", xb, 0.0), W.BOW[3], side)
    near = b.math("LESS_THAN", ad, b.math("MAXIMUM", side, b.math("ADD", more, b.math("MULTIPLY", b.math("MAXIMUM", xb, 0.0), open_))))
    there = wake._mul(b, near, b.math("GREATER_THAN", b.math("ADD", xb, more), 0.0), b.math("LESS_THAN", share, b.math("MULTIPLY", last, 1.1)),
                      b.math("LESS_THAN", ad, w["reach"]), b.math("GREATER_THAN", w["U"], SLOW),
                      b.math("GREATER_THAN", b.math("ABSOLUTE", born), W.KELVIN_NOW[0]))
    if variable:
        # Either pass can still have height. Include the pressure ridge beside the live bow.
        there = b.math("MULTIPLY", there, b.math("LESS_THAN", w["age"], W.release.OLD[1]))
        for f in layers:
            distance, speed, _ = wake.travel_nodes(b, f, knots, hull, True)
            margin = b.math("MULTIPLY_ADD", distance, .36, more)
            live = wake._mul(b, b.math("LESS_THAN", b.math("ABSOLUTE", f["d"]), margin),
                             b.math("GREATER_THAN", speed, W.KELVIN_NOW[0]),
                             b.math("LESS_THAN", f["age"], W.release.OLD[1]))
            there = b.math("MAXIMUM", there, live)
        pressure = wake._mul(b, b.math("GREATER_THAN", attached, b.math("MULTIPLY", more, -1.)),
                             b.math("LESS_THAN", ad, side), b.math("GREATER_THAN", knots, W.KELVIN_NOW[0]))
        there = b.math("MAXIMUM", there, pressure)
        if m.get("groups"):
            packet, extent = wake.following(b, m, *place, hull, False)
            initial = b.math("MULTIPLY", there, b.math("LESS_THAN", hull["mix"], 1.))
            there = b.math("MAXIMUM", initial, b.math("MAXIMUM", pressure, extent))
        # Keep the subdivision level independent of the passing crest. The release
        # can cross points where the passage picture has zero speed or ends.
        can = b.math("MULTIPLY_ADD", view, -.75, 1.)
        share = b.math("DIVIDE", size, can)
        last = 1.8
        carries = b.ramp(share, .9, last, 1., 0., smooth=True)
        there = b.math("MULTIPLY", there, b.math("LESS_THAN", share, 2.))
    # (how much height a face can carry goes with it to the finer points; none at a point that a face left as it is has too)
    left = b.new("GeometryNodeFieldOnDomain", data_type="FLOAT", domain="FACE")
    b.put(next(k for k in left.inputs if k.enabled), b.math("SUBTRACT", 1.0, there))
    left = b.math("GREATER_THAN", next(k for k in left.outputs if k.enabled), 0.001)
    mark = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT")
    b.put(mark.inputs["Geometry"], g[0])
    mark.inputs["Name"].default_value = "fr_ww"
    b.put(next(s for s in mark.inputs if s.name == "Value" and s.enabled), b.math("MULTIPLY", carries, b.math("SUBTRACT", 1.0, left)))
    part = b.new("GeometryNodeSeparateGeometry", domain="FACE")
    b.put(part.inputs["Geometry"], mark.outputs[0])
    b.put(part.inputs["Selection"], there)
    heights = []
    for f in layers if variable else [w]:
        distance, speed, wh = wake.travel_nodes(b, f, knots, hull, variable)
        heights.append(wake.kelvin_nodes(b, distance, f["d"], f["U"], wh, f["reach"], speed, None)[2]())
    if m and m.get("groups"):
        heights.append(packet)
    ahead = wake._mul(b, b.ramp(b.math("DIVIDE", w["lead"], length), 0.5, 1.0, 0.0, 1.0), wake._up(b, knots, *W.KELVIN_NOW))
    live = b.math("MULTIPLY", knots, W.KNOT) if variable else w["U"]
    high = b.math("MULTIPLY_ADD", wake.bow_nodes(b, attached, w["d"], live, hull)[2], ahead, wake._sum(b, heights))

    def named(name):
        n = b.new("GeometryNodeInputNamedAttribute", data_type="FLOAT")
        n.inputs["Name"].default_value = name
        return next(k for k in n.outputs if k.name == "Attribute" and k.enabled)

    def keep(geometry, name, value):
        n = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT")
        b.put(n.inputs["Geometry"], geometry)
        n.inputs["Name"].default_value = name
        b.put(next(k for k in n.inputs if k.name == "Value" and k.enabled), value)
        return n.outputs[0]

    def finer(mesh, level):
        n = b.new("GeometryNodeSubdivideMesh")
        b.put(n.inputs["Mesh"], mesh)
        n.inputs["Level"].default_value = level
        return n.outputs[0]
    # a piece's rim: no crack where one that is cut finer lies beside it – there every piece goes straight between the points
    # they all have (those of ``CUT``)
    alone = b.new("GeometryNodeFieldOnDomain", data_type="FLOAT", domain="EDGE")
    b.put(next(k for k in alone.inputs if k.enabled), b.math("LESS_THAN", b.new("GeometryNodeInputMeshEdgeNeighbors").outputs[0], 1.5))
    alone = next(k for k in alone.outputs if k.enabled)
    cut = b.new("GeometryNodeJoinGeometry")
    rest = part.outputs["Selection"]
    for level in (CUT,) + FAR:                          # the near faces first, then those that need more cuts
        mine = rest
        if level != FAR[-1]:
            most = 1.0 if level == CUT else 2.0 ** (level - CUT) * FACES / 4.0
            some = b.new("GeometryNodeSeparateGeometry", domain="FACE")
            b.put(some.inputs["Geometry"], rest)
            b.put(some.inputs["Selection"], b.math("MAXIMUM", b.math("LESS_THAN", share, most), b.math("LESS_THAN", last, 2.0)))
            mine, rest = some.outputs["Selection"], some.outputs["Inverted"]
        mine = keep(finer(mine, CUT), "fr_wz", high)
        if level != CUT:
            mine = finer(mine, level - CUT)
        b.put(cut.inputs[0], keep(mine, "fr_wr", b.math("GREATER_THAN", alone, 0.0)))
    z = b.math("MULTIPLY", wake._lerp(b, high, named("fr_wz"), named("fr_wr")), named("fr_ww"))
    move = b.new("GeometryNodeSetPosition")
    b.put(move.inputs["Geometry"], cut.outputs[0])
    b.put(move.inputs["Offset"], b.comb(0.0, 0.0, z))
    join = b.new("GeometryNodeJoinGeometry")
    b.put(join.inputs[0], move.outputs[0])
    b.put(join.inputs[0], part.outputs["Inverted"])
    plain = b.new("GeometryNodeSetPosition")                 # the 3D view: the points as they are, lifted
    b.put(plain.inputs["Geometry"], g[0])
    b.put(plain.inputs["Selection"], there)
    b.put(plain.inputs["Offset"], b.comb(0.0, 0.0, b.math("MULTIPLY", high, carries)))
    pick = b.new("GeometryNodeSwitch", input_type="GEOMETRY")
    b.put(pick.inputs["Switch"], view)
    b.put(pick.inputs["False"], join.outputs[0])
    b.put(pick.inputs["True"], plain.outputs[0])
    result = pick.outputs[0]
    if variable and m.get("until") is not None:
        off = b.new("GeometryNodeSwitch", input_type="GEOMETRY")
        b.put(off.inputs["Switch"], b.math("GREATER_THAN", wake.channel(b, "t"), m["until"]))
        b.put(off.inputs["True"], g[0])
        b.put(off.inputs["False"], result)
        result = off.outputs[0]
    b.put(o.inputs[0], result)


def install(m: dict) -> None:
    """The film's map is new: the tree that reads it, made again in place."""
    _tree("map", m)


def _follow(ob, path: str, scene, key: str) -> bool:
    """``ob.path`` = the scene's number ``key``."""
    src = f'["{key}"]'
    ad = ob.animation_data
    fc = ad.drivers.find(path) if ad is not None else None
    if fc is not None and len(fc.driver.variables) == 1:
        t = fc.driver.variables[0].targets[0]
        if t.id == scene and t.data_path == src:
            return False
    fc = fc or ob.driver_add(path)
    d = fc.driver
    d.type = "AVERAGE"
    for v in list(d.variables):
        d.variables.remove(v)
    var = d.variables.new()
    var.name, var.type = "v", "SINGLE_PROP"
    var.targets[0].id_type = "SCENE"
    var.targets[0].id = scene
    var.targets[0].data_path = src
    return True


def take_off(ob) -> bool:
    from . import wake_fast
    mod = ob.modifiers.get(MOD)
    if mod is None:
        return False
    for ident in wake_fast._ids(mod.node_group).values() if mod.node_group is not None else ():
        wake_fast._undrive(ob, f'modifiers["{MOD}"].properties.inputs.{ident}.value')
    ob.modifiers.remove(mod)
    return True


def sync(scene) -> bool:
    """After a change of the sea, the vessel or a build. Cheap when nothing changed; True when something did."""
    from . import vessel_work, wake_fast
    ob = wake_fast._sea() if not wake_fast._HELD[0] else None
    if ob is None:
        return False
    lay, kind = vessel_work.stored_layout(scene), wake.shown(scene)
    if kind not in LIVE or not lay:
        return take_off(ob)
    ng = _tree(kind) if kind == "straight" else next(
        (g for g in bpy.data.node_groups if g.library is None and g.get("fr_waves_tree") == "map"), None)
    if ng is None:
        return take_off(ob)
    mod = ob.modifiers.get(MOD)
    new = []
    if mod is not None and mod.node_group != ng:
        take_off(ob)
        mod = None
    if mod is None:
        mod = ob.modifiers.new(MOD, "NODES")
        mod.show_expanded = False
        mod.node_group = ng
        new.append(True)
    new.append(sea_order.ensure(ob.modifiers))
    ids = wake_fast._ids(ng)
    mid, cur = lay.get("mid") or (0.0, 0.0), lay.get("cur") or (0.0, 0.0)
    vals = (mid[0], mid[1], lay.get("sign", 1.0), lay.get("hl", 1.0), lay.get("hb", 1.0), cur[0], cur[1],
            1.0 if lay.get("trail") else 0.0)
    new += [wake_fast._put(mod, ids[n], float(v)) for n, v in zip(FIXED, vals)]
    for key in LIVE[kind]:
        if key in scene:
            new.append(_follow(ob, f'modifiers["{MOD}"].properties.inputs.{ids[key]}.value', scene, key))
    if any(new):
        ob.update_tag()
    return any(new)
