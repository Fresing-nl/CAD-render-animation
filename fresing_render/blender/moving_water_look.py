"""The look of moving water (task 0862b: a plain white; foam with bubbles, ripples and spray are 0862c's). It reads what
``moving_water.py`` writes on every point: ``fr_depth``, ``fr_foam`` (0 … 1), ``fr_stir``, ``fr_cloud``, ``fr_c1`` / ``fr_c2`` /
``fr_mix`` (how far the surface's pattern drifted, in two phases). Raise ``moving_water.LOOK`` when it changes."""

from __future__ import annotations

import bpy

from . import live_made

FOAM = "FR moving foam"
TAG = "fr_moving_water"          # on what is made here (``moving_water.sweep`` takes it away with the last tick)


def water(river, name: str):
    """The river's own material with a plain white over it where the water foams: beside the window nothing changes."""
    mat = river.copy()
    for k in [k for k in mat.keys() if k.startswith("fr_water")]:
        del mat[k]                                   # (it is no body's own material: ``maker_water`` leaves it alone)
    mat.name, mat[TAG] = name, "look"
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output), None)
    if out is None or not out.inputs["Surface"].links:
        return mat
    base = out.inputs["Surface"].links[0].from_socket
    at = nt.nodes.new("ShaderNodeAttribute")
    at.name, at.attribute_type, at.attribute_name = FOAM, "GEOMETRY", "fr_foam"
    share = nt.nodes.new("ShaderNodeMapRange")
    share.interpolation_type = "SMOOTHSTEP"
    share.inputs["From Min"].default_value, share.inputs["From Max"].default_value = 0.06, 0.55
    share.inputs["To Max"].default_value = 0.85
    nt.links.new(at.outputs["Fac"], share.inputs["Value"])
    white = nt.nodes.new("ShaderNodeBsdfPrincipled")
    white.inputs["Base Color"].default_value = (0.80, 0.84, 0.84, 1.0)
    white.inputs["Roughness"].default_value = 0.6
    mix = nt.nodes.new("ShaderNodeMixShader")
    x, y = out.location
    out.location = (x + 400, y)
    for n, dx, dy in ((at, -300, 260), (share, -100, 260), (white, -100, -320), (mix, 180, 0)):
        n.location = (x + dx, y + dy)
    nt.links.new(share.outputs["Result"], mix.inputs[0])
    nt.links.new(base, mix.inputs[1])
    nt.links.new(white.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def drops(ob) -> None:
    """The points of ``ob`` as small balls, drawn out along their way as an open shutter sees them (Geometry Nodes)."""
    mat = live_made.made("materials", bpy.data.materials.new("FR moving water drops"))
    mat[TAG] = "spray"
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.86, 0.90, 0.92, 1.0)
    b.inputs["Roughness"].default_value = 0.2
    b.inputs["Alpha"].default_value = 0.7
    ng = live_made.made("node_groups", bpy.data.node_groups.new("FR moving water drops", "GeometryNodeTree"))
    ng[TAG] = "spray"
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    ball = N.new("GeometryNodeMeshIcoSphere")
    ball.inputs["Radius"].default_value, ball.inputs["Subdivisions"].default_value = 1.0, 1
    paint = N.new("GeometryNodeSetMaterial")
    paint.inputs["Material"].default_value = mat
    put = N.new("GeometryNodeInstanceOnPoints")
    speed = N.new("GeometryNodeInputNamedAttribute")
    speed.data_type = "FLOAT_VECTOR"
    speed.inputs["Name"].default_value = "speed"
    size = N.new("GeometryNodeInputNamedAttribute")
    size.data_type = "FLOAT"
    size.inputs["Name"].default_value = "radius"
    turn = N.new("FunctionNodeAlignRotationToVector")
    turn.axis = "Z"
    fast = N.new("ShaderNodeVectorMath")
    fast.operation = "LENGTH"
    long_ = N.new("ShaderNodeMath")
    long_.operation = "MULTIPLY_ADD"
    long_.inputs[1].default_value = 0.006
    xyz = N.new("ShaderNodeCombineXYZ")
    L.new(speed.outputs["Attribute"], turn.inputs["Vector"])
    L.new(speed.outputs["Attribute"], fast.inputs[0])
    L.new(fast.outputs["Value"], long_.inputs[0])
    L.new(size.outputs["Attribute"], long_.inputs[2])
    L.new(size.outputs["Attribute"], xyz.inputs[0])
    L.new(size.outputs["Attribute"], xyz.inputs[1])
    L.new(long_.outputs[0], xyz.inputs[2])
    L.new(ball.outputs["Mesh"], paint.inputs["Geometry"])
    L.new(paint.outputs["Geometry"], put.inputs["Instance"])
    L.new(gi.outputs[0], put.inputs["Points"])
    L.new(turn.outputs["Rotation"], put.inputs["Rotation"])
    L.new(xyz.outputs["Vector"], put.inputs["Scale"])
    L.new(put.outputs["Instances"], go.inputs[0])
    ob.modifiers.new("FR moving water drops", "NODES").node_group = ng
