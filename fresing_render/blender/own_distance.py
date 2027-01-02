"""1046c. One shared geometry node group. Only the extra faces of personal pieces disappear."""
import bpy
import numpy as np

ATTR = "fr_fitting_detail"
NAME = "FR • Distant fittings"


def mark(me, detail):
    if any(detail):
        a = me.attributes.new(ATTR, "BOOLEAN", "FACE")
        a.data.foreach_set("value", np.asarray(detail, bool))


def attach(ob):
    mod = ob.modifiers.get(NAME)
    if ATTR not in ob.data.attributes:
        if mod and mod.type == "NODES" and mod.node_group == bpy.data.node_groups.get(NAME):
            ob.modifiers.remove(mod)
        return
    if mod or not hasattr(bpy.types, "GeometryNodeInputActiveCamera"):
        return
    group = bpy.data.node_groups.get(NAME) or _group()
    ob.modifiers.new(NAME, "NODES").node_group = group


def _group():
    tree = bpy.data.node_groups.new(NAME, 'GeometryNodeTree')
    for direction in ('INPUT', 'OUTPUT'):
        tree.interface.new_socket(name="Geometry", in_out=direction, socket_type='NodeSocketGeometry')
    node, link = tree.nodes.new, tree.links.new
    camera = node("GeometryNodeObjectInfo")
    camera.transform_space = "RELATIVE"
    link(node("GeometryNodeInputActiveCamera").outputs[0], camera.inputs["Object"])
    distance = node("ShaderNodeVectorMath")
    distance.operation = 'DISTANCE'
    link(camera.outputs["Location"], distance.inputs[0])
    link(node("GeometryNodeInputPosition").outputs[0], distance.inputs[1])
    far = node("FunctionNodeCompare")
    far.operation = "GREATER_THAN"
    far.inputs[1].default_value = 65.
    link(distance.outputs["Value"], far.inputs[0])
    attr = node("GeometryNodeInputNamedAttribute")
    attr.data_type = "BOOLEAN"
    attr.inputs["Name"].default_value = ATTR
    both = node("FunctionNodeBooleanMath")
    both.operation = 'AND'
    link(attr.outputs["Attribute"], both.inputs[0])
    link(far.outputs[0], both.inputs[1])
    drop = node("GeometryNodeDeleteGeometry")
    drop.domain = "FACE"
    link(node("NodeGroupInput").outputs[0], drop.inputs["Geometry"])
    link(both.outputs[0], drop.inputs["Selection"])
    link(drop.outputs[0], node("NodeGroupOutput").inputs[0])
    return tree
