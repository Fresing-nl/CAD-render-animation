"""Wind for the Real place plant instancer. No realised copies, no frame handler."""
import bpy

from . import maker_scatter as MS, mountain_pieces, weather_fx


def group():
    name = "FR seasonal plant wind"
    ng = bpy.data.node_groups.get(name)
    if ng is not None:
        return ng
    # Retain exactly the same collection ordering and rotations as the stills.
    ng = mountain_pieces._stone_group().copy()
    ng.name = name
    for axis in "XY":
        MS._sock(ng, "Wind "+axis, "INPUT", "NodeSocketFloat", 0.)
    t = MS._Tree(ng)
    gi = next(n for n in ng.nodes if n.type == "GROUP_INPUT")
    inst = next(n for n in ng.nodes if n.bl_idname == "GeometryNodeInstanceOnPoints")
    rot = inst.inputs["Rotation"].links[0].from_socket
    pos = t.out(t.n("GeometryNodeInputPosition"))
    secs = t.out(t.n("GeometryNodeInputSceneTime"), "Seconds")
    # Broad gusts pass through several neighbours. Smaller ripples arrive
    # out of phase. Rotation about each foot moves the tip most.
    phase = t.out(t.n("ShaderNodeVectorMath", {0: pos, 1: (.74, .41, .18)}, operation="DOT_PRODUCT"), "Value")
    gust = t.math("SINE", t.math("SUBTRACT", t.math("MULTIPLY", secs, 2.4), phase))
    ripple = t.math("SINE", t.math("ADD", t.math("MULTIPLY", secs, 5.3), t.attr("fr_yaw", "FLOAT")))
    wave = t.math("ADD", .61, t.math("ADD", t.math("MULTIPLY", .32, gust), t.math("MULTIPLY", .14, ripple)))
    angle = t.math("MULTIPLY", wave, t.attr("fr_flex", "FLOAT"))
    axes = t.out(t.n("ShaderNodeCombineXYZ", {
        "X": t.math("MULTIPLY", t.math("MULTIPLY", angle, -1), gi.outputs["Wind Y"]),
        "Y": t.math("MULTIPLY", angle, gi.outputs["Wind X"])}))
    turn = t.out(t.n("FunctionNodeEulerToRotation", {0: axes}))
    spun = t.out(t.n("FunctionNodeRotateRotation", {"Rotation": rot, "Rotate By": turn}, rotation_space="GLOBAL"))
    ng.links.new(spun, inst.inputs["Rotation"])
    return ng


def bind(scene, ob):
    """At handover use the lasting scene, never the temporary builder."""
    mod = ob.modifiers["Plants"]
    for axis in "XY":
        key = weather_fx._ident(mod.node_group, "Wind "+axis)
        weather_fx._drive(ob, mod, key, "min(max(w, 0), 16) * d",
                          {"w": "wind", "d": "wind_"+axis.lower()}, scene)
        # A project without weather has no channels and the plants stand still.
        for var in ob.animation_data.drivers[-1].driver.variables:
            target = var.targets[0]
            target.use_fallback_value = True
            target.fallback_value = 0.


def flexibility(p):
    if p["plant"] in ("fallen_limb", "litter", "moss_mat", "trodden"):
        return 0.
    if p["role"] == "herbs":
        return .026
    if p["role"] in ("young", "saplings", "shrubs"):
        return .009
    return .0015
