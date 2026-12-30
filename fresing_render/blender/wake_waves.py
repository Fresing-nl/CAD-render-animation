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

from ..core import vessel_work as VW
from ..core import wake as W
from . import wake

MOD = "Wake waves"
VERSION = 4
CUT = 2                              # how often a face is cut in two each way, in a render. In the 3D view none is: the cutting
#                                      alone took 100 ms a frame while playing, and the shading draws the waves' fine shape
FACES = 6.0                          # so many faces a wave at least; half as many: no height at all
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
    layers, _place, knots = wake.straight_nodes(b, ins, hull) if m is None else wake.map_nodes(b, ins, hull, m)
    w = wake.reached(b, layers)
    xb = b.math("ADD", w["xs"], w["lead"])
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
    carries = b.ramp(share, 0.5, 1.8, 1.0, 0.0, smooth=True)
    ad = b.math("ABSOLUTE", w["d"])
    more = b.math("MULTIPLY", size, 2.0)
    open_ = b.math("MINIMUM", 0.36, b.math("MULTIPLY_ADD", b.math("SUBTRACT", 1.0, narrow), 1.0, b.math("MULTIPLY", tp, 2.4)))
    # (all the wave at a ship's bow, which stands wider than the wedge there: no face at the rim of the finer part is lifted, or
    # it opens a crack)
    side = b.math("MULTIPLY_ADD", b.math("MULTIPLY", ins["Half beam"], b.math("SUBTRACT", 1.0, narrow)), 1.0 + 3.0 * W.BOW[2], more)
    side = b.math("MULTIPLY_ADD", b.math("MAXIMUM", xb, 0.0), W.BOW[3], side)
    near = b.math("LESS_THAN", ad, b.math("MAXIMUM", side, b.math("ADD", more, b.math("MULTIPLY", b.math("MAXIMUM", xb, 0.0), open_))))
    there = wake._mul(b, near, b.math("GREATER_THAN", b.math("ADD", xb, more), 0.0), b.math("LESS_THAN", share, 2.0),
                      b.math("LESS_THAN", ad, w["reach"]), b.math("GREATER_THAN", w["U"], SLOW),
                      b.math("GREATER_THAN", b.math("ABSOLUTE", knots), W.KELVIN_NOW[0]))
    # (how much height a face can carry goes with it to the finer points)
    mark = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="POINT")
    b.put(mark.inputs["Geometry"], g[0])
    mark.inputs["Name"].default_value = "fr_ww"
    b.put(next(s for s in mark.inputs if s.name == "Value" and s.enabled), carries)
    part = b.new("GeometryNodeSeparateGeometry", domain="FACE")
    b.put(part.inputs["Geometry"], mark.outputs[0])
    b.put(part.inputs["Selection"], there)
    cut = b.new("GeometryNodeSubdivideMesh")
    b.put(cut.inputs["Mesh"], part.outputs["Selection"])
    cut.inputs["Level"].default_value = CUT
    _aft, _off, height, _crest = wake.kelvin_nodes(b, xb, w["d"], w["U"], hull, w["reach"], knots, None)
    have = b.new("GeometryNodeInputNamedAttribute", data_type="FLOAT")
    have.inputs["Name"].default_value = "fr_ww"
    ahead = wake._mul(b, b.ramp(b.math("DIVIDE", w["lead"], length), 0.5, 1.0, 0.0, 1.0), wake._up(b, knots, *W.KELVIN_NOW))
    high = b.math("MULTIPLY_ADD", wake.bow_nodes(b, xb, w["d"], w["U"], hull)[2], ahead, height())
    z = b.math("MULTIPLY", high, next(s for s in have.outputs if s.name == "Attribute" and s.enabled))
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
    b.put(o.inputs[0], pick.outputs[0])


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
    want = len(ob.modifiers) - 1 - (ob.modifiers.get(wake_fast.MOD) is not None)
    have = ob.modifiers.find(MOD)
    if have != want:
        ob.modifiers.move(have, want)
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
