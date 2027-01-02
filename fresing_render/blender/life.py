"""Build the 0806 frame table as a Geometry Nodes instancer. No playback callbacks."""
import bpy
import numpy as np

from ..core import life


def material():
    m = bpy.data.materials.new("Life plumage")
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = .83
    b.inputs["Sheen Weight"].default_value = .12
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "col"
    nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 95.
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .24
    bump.inputs["Distance"].default_value = .001
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], b.inputs["Normal"])
    return m


def shapes(name, poses, mat):
    """The pose shapes (points, faces, colours rgb or rgba, rest points or None) in a collection of their own that is never drawn itself."""
    col = bpy.data.collections.new(name)
    for i, (p, f, c) in enumerate(poses):
        me = bpy.data.meshes.new(f"{name} {i:03d}")
        me.from_pydata(np.asarray(p).tolist(), [], f)
        c = np.asarray(c, np.float32)
        if c.shape[1] == 3:
            c = np.c_[c, np.ones(len(c), np.float32)]
        me.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())
        me.shade_smooth()
        me.materials.append(mat)
        ob = bpy.data.objects.new(me.name, me)
        col.objects.link(ob)
    return col


def table(scene, name, col, pos, rot, pose, scale, first):
    """pos, rot (F, N, 3), pose (F, N), scale (N,). ``first`` = the frame of row 0."""
    F, N = pose.shape
    tm = bpy.data.meshes.new(name + " table")
    tm.vertices.add(F * N)
    tm.vertices.foreach_set("co", np.asarray(pos, np.float32).ravel())
    tm.attributes.new("rot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.asarray(rot, np.float32).ravel())
    tm.attributes.new("pose", "INT", "POINT").data.foreach_set("value", np.asarray(pose, np.int32).ravel())
    to = bpy.data.objects.new(name + " table", tm)
    to["fr_life"] = "table"
    scene.collection.objects.link(to)
    to.hide_render = to.hide_viewport = True
    me = bpy.data.meshes.new(name)
    me.vertices.add(N)
    me.attributes.new("size", "FLOAT", "POINT").data.foreach_set("value", np.asarray(scale, np.float32))
    ob = bpy.data.objects.new(name, me)
    ob["fr_life"] = "display"
    ob.hide_select = True
    scene.collection.objects.link(ob)
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n, k = ng.nodes.new, ng.links.new
    gi, go = n("NodeGroupInput"), n("NodeGroupOutput")
    t = n("GeometryNodeInputSceneTime")

    def math_(op, a, b=None, c=None):
        m = n("ShaderNodeMath")
        m.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                k(v, m.inputs[i])
        return m.outputs[0]

    row = math_("MINIMUM", math_("MAXIMUM", math_("FLOOR", math_("SUBTRACT", t.outputs["Frame"], first)), 0), F - 1)
    idx = math_("ADD", math_("MULTIPLY", row, N), n("GeometryNodeInputIndex").outputs[0])
    oi = n("GeometryNodeObjectInfo")
    oi.inputs["Object"].default_value = to

    def sample(kind, attr):
        s = n("GeometryNodeSampleIndex")
        s.data_type = kind
        k(oi.outputs["Geometry"], s.inputs["Geometry"])
        k(idx, s.inputs["Index"])
        if attr is None:
            k(n("GeometryNodeInputPosition").outputs[0], s.inputs["Value"])
        else:
            a = n("GeometryNodeInputNamedAttribute")
            a.data_type = kind
            a.inputs["Name"].default_value = attr
            k(a.outputs["Attribute"], s.inputs["Value"])
        return s.outputs["Value"]

    sp = n("GeometryNodeSetPosition")
    k(gi.outputs[0], sp.inputs["Geometry"])
    k(sample("FLOAT_VECTOR", None), sp.inputs["Position"])
    ci = n("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = col
    ci.inputs["Separate Children"].default_value = True
    ins = n("GeometryNodeInstanceOnPoints")
    k(sp.outputs[0], ins.inputs["Points"])
    k(ci.outputs[0], ins.inputs["Instance"])
    ins.inputs["Pick Instance"].default_value = True
    k(sample("INT", "pose"), ins.inputs["Instance Index"])
    k(sample("FLOAT_VECTOR", "rot"), ins.inputs["Rotation"])
    sz = n("GeometryNodeInputNamedAttribute")
    sz.data_type = "FLOAT"
    sz.inputs["Name"].default_value = "size"
    k(sz.outputs["Attribute"], ins.inputs["Scale"])
    k(ins.outputs[0], go.inputs[0])
    m = ob.modifiers.new("Life", "NODES")
    m.node_group = ng
    return ob



def draw(scene, batches):
    for batch in batches:
        kind, tracks = batch.kind, batch.tracks
        name = "Life " + kind.label + (" far" if batch.far else "")
        numbers, index = np.unique(np.stack([t.pose for t in tracks], 1), return_inverse=True)
        poses = (kind.shape(int(n), batch.far) for n in numbers)
        col = shapes(name, poses, material())
        table(scene, name, col, np.stack([t.xyz for t in tracks], 1),
              np.stack([t.rot for t in tracks], 1), index.reshape(-1, len(tracks)),
              [t.scale for t in tracks], scene.frame_start)
