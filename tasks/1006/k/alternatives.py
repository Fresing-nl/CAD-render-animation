"""1006k. Replace the disposable grid only. Both variants keep real instances."""
import bpy


def as_collection(scene, col):
    scene.collection.children.unlink(col)
    instancer = bpy.data.objects.new("Grid instance", None)
    instancer.instance_type = "COLLECTION"
    instancer.instance_collection = col
    scene.collection.objects.link(instancer)


def as_nodes(col, parts):
    points = bpy.data.meshes.new("Placements")
    points.from_pydata([ob.location[:] for ob in parts], [], [])
    source = bpy.data.objects.new("Box source", parts[0].data)
    holder = bpy.data.objects.new("Grid", points)
    group = bpy.data.node_groups.new("Grid", "GeometryNodeTree")
    for direction in ("INPUT", "OUTPUT"):
        group.interface.new_socket(name="Geometry", in_out=direction, socket_type="NodeSocketGeometry")
    incoming = group.nodes.new("NodeGroupInput")
    output = group.nodes.new("NodeGroupOutput")
    info = group.nodes.new("GeometryNodeObjectInfo")
    info.inputs["Object"].default_value = source
    info.inputs["As Instance"].default_value = True
    node = group.nodes.new("GeometryNodeInstanceOnPoints")
    group.links.new(incoming.outputs["Geometry"], node.inputs["Points"])
    group.links.new(info.outputs["Geometry"], node.inputs["Instance"])
    group.links.new(node.outputs["Instances"], output.inputs["Geometry"])
    holder.modifiers.new(name="Instances", type="NODES").node_group = group
    col.objects.link(holder)
    bpy.data.batch_remove(ids=parts)
