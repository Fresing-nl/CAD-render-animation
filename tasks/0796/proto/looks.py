"""Task 0796 prototype: the look – the app's own river material + foam and ripples carried by the flow; the spray."""
import bpy


def _noise(nt, vec, scale, detail=3.0, kind="ShaderNodeTexNoise"):
    n = nt.nodes.new(kind)
    n.inputs["Scale"].default_value = scale
    if "Detail" in n.inputs:
        n.inputs["Detail"].default_value = detail
    nt.links.new(vec, n.inputs["Vector"])
    return n


def _attr(nt, name):
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = name
    return a


def _math(nt, op, a, b=None, clamp=False):
    m = nt.nodes.new("ShaderNodeMath")
    m.operation = op
    m.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            m.inputs[i].default_value = v
        else:
            nt.links.new(v, m.inputs[i])
    return m.outputs[0]


def _drifted(nt):
    """The point's place before the flow carried it, in two phases, and the first one's share."""
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    out = []
    for n in ("fr_c1", "fr_c2"):
        s = nt.nodes.new("ShaderNodeVectorMath")
        s.operation = "SUBTRACT"
        nt.links.new(pos, s.inputs[0])
        nt.links.new(_attr(nt, n).outputs["Vector"], s.inputs[1])
        out.append(s.outputs[0])
    return out, _attr(nt, "fr_mix").outputs["Fac"]


def _two(nt, vecs, mix, make):
    a, b = make(vecs[0]), make(vecs[1])
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "FLOAT"
    nt.links.new(mix, m.inputs["Factor"])
    nt.links.new(b, m.inputs["A"])
    nt.links.new(a, m.inputs["B"])
    return m.outputs["Result"]


def water(river):
    mat = river.copy()
    mat.name = "FR moving water"
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output)
    base = out.inputs["Surface"].links[0].from_socket
    vecs, mix = _drifted(nt)
    foam = _attr(nt, "fr_foam").outputs["Fac"]
    stir = _attr(nt, "fr_stir").outputs["Fac"]
    # ripples carried by the flow, only where the water is stirred
    rip = _two(nt, vecs, mix, lambda v: _noise(nt, v, 5.5, 4.0).outputs[0])
    amt = _math(nt, "MINIMUM", _math(nt, "ADD", _math(nt, "MULTIPLY", stir, 1.1), _math(nt, "MULTIPLY", foam, 0.6)), 1.0)
    # the lace of foam: bubbles' cells, torn by a coarser noise; more foam = more of it closed
    cells = _two(nt, vecs, mix, lambda v: _noise(nt, v, 9.0, 1.0, "ShaderNodeTexVoronoi").outputs["Distance"])
    torn = _two(nt, vecs, mix, lambda v: _noise(nt, v, 2.6, 5.0).outputs[0])
    lace = _math(nt, "ADD", _math(nt, "MULTIPLY", torn, 1.15), _math(nt, "MULTIPLY", cells, 0.55))
    thr = _math(nt, "SUBTRACT", 1.25, _math(nt, "MULTIPLY", _math(nt, "POWER", foam, 0.55), 1.05))
    mask = nt.nodes.new("ShaderNodeMapRange")
    mask.interpolation_type = "SMOOTHSTEP"
    nt.links.new(_math(nt, "SUBTRACT", lace, thr), mask.inputs["Value"])
    mask.inputs["From Min"].default_value = 0.0
    mask.inputs["From Max"].default_value = 0.30
    mask.inputs["To Max"].default_value = 0.93
    mask = _math(nt, "MULTIPLY", mask.outputs[0], _math(nt, "MULTIPLY", foam, 6.0, True))
    # bump on top of the river's own waves
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.05
    nt.links.new(amt, bump.inputs["Strength"])
    nt.links.new(rip, bump.inputs["Height"])
    olds = {}
    for n in list(nt.nodes):
        if n.type.startswith("BSDF") and "Normal" in n.inputs and n.inputs["Normal"].links:
            s = n.inputs["Normal"].links[0].from_socket
            olds.setdefault(s, []).append(n)
    if olds:
        s, ns = max(olds.items(), key=lambda k: len(k[1]))
        nt.links.new(s, bump.inputs["Normal"])
        for n in ns:
            nt.links.new(bump.outputs[0], n.inputs["Normal"])
    white = nt.nodes.new("ShaderNodeBsdfPrincipled")
    white.inputs["Base Color"].default_value = (0.78, 0.82, 0.82, 1)
    white.inputs["Roughness"].default_value = 0.55
    white.inputs["Subsurface Weight"].default_value = 0.0
    fb = nt.nodes.new("ShaderNodeBump")
    fb.inputs["Distance"].default_value = 0.03
    fb.inputs["Strength"].default_value = 0.8
    nt.links.new(lace, fb.inputs["Height"])
    nt.links.new(fb.outputs[0], white.inputs["Normal"])
    m = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mask, m.inputs[0])
    nt.links.new(base, m.inputs[1])
    nt.links.new(white.outputs[0], m.inputs[2])
    nt.links.new(m.outputs[0], out.inputs["Surface"])
    return mat


def spray(ob):
    """Points -> drops drawn out along their way (as an open shutter sees them): no motion blur needed."""
    mat = bpy.data.materials.new("FR spray")
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.86, 0.90, 0.92, 1)
    b.inputs["Roughness"].default_value = 0.12
    b.inputs["Alpha"].default_value = 0.62
    ng = bpy.data.node_groups.new("FR spray", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    ico = N.new("GeometryNodeMeshIcoSphere")
    ico.inputs["Radius"].default_value = 1.0
    ico.inputs["Subdivisions"].default_value = 2
    inst = N.new("GeometryNodeInstanceOnPoints")
    sp = N.new("GeometryNodeInputNamedAttribute")
    sp.data_type = "FLOAT_VECTOR"
    sp.inputs["Name"].default_value = "speed"
    ra = N.new("GeometryNodeInputNamedAttribute")
    ra.data_type = "FLOAT"
    ra.inputs["Name"].default_value = "radius"
    al = N.new("FunctionNodeAlignRotationToVector")
    al.axis = "Z"
    L.new(sp.outputs[0], al.inputs["Vector"])
    ln = N.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    L.new(sp.outputs[0], ln.inputs[0])
    st = N.new("ShaderNodeMath")
    st.operation = "MULTIPLY_ADD"
    L.new(ln.outputs["Value"], st.inputs[0])
    st.inputs[1].default_value = 0.006
    L.new(ra.outputs[0], st.inputs[2])
    cx = N.new("ShaderNodeCombineXYZ")
    L.new(ra.outputs[0], cx.inputs[0])
    L.new(ra.outputs[0], cx.inputs[1])
    L.new(st.outputs[0], cx.inputs[2])
    sm = N.new("GeometryNodeSetMaterial")
    sm.inputs["Material"].default_value = mat
    L.new(gi.outputs[0], inst.inputs["Points"])
    L.new(ico.outputs[0], sm.inputs[0])
    L.new(sm.outputs[0], inst.inputs["Instance"])
    L.new(al.outputs[0], inst.inputs["Rotation"])
    L.new(cx.outputs[0], inst.inputs["Scale"])
    L.new(inst.outputs[0], go.inputs[0])
    ob.modifiers.new("FR spray", "NODES").node_group = ng
