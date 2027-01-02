"""What machines in the sea do to materials (task 0874): foam in the sea's own where ``wading.py`` says so, and the parts' wet band,
drying, and sand. ``surroundings`` takes the foam's node out before it gives the water new numbers (``detach``); the next picture
puts it back."""

from __future__ import annotations

import bpy

from ..core import sea_order as sea_order  # used by wading.look
from . import live_made

TAG = "fr_wading"
FOAM = "FR wading foam"
NODE = "fr_wading_foam"
VERSION = 2                      # raise it when the nodes change
CONTACT = "FR edge foam"


# ---------------------------------------------------------------------------------------------------- the sea's foam

def _foam_group():
    """Shader in, shader with foam where the moving water says so out."""
    ng = next((g for g in bpy.data.node_groups if g.library is None and g.get(TAG) == f"foam {VERSION}"), None)
    if ng is not None:
        return ng
    from . import moving_water_look as L
    from . import surroundings as S
    from .moving_water import TAG as WATER
    ng = live_made.made("node_groups", bpy.data.node_groups.new(FOAM, "ShaderNodeTree"))
    ng[TAG], ng[WATER] = f"foam {VERSION}", "sea"
    ng.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader")
    ng.interface.new_socket("Edge", in_out="INPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    b = S._NB(ng)
    gin, gout = b.new("NodeGroupInput").outputs, b.new("NodeGroupOutput").inputs
    foam = b.sep(L._two(b, "fr_df"))["Y"]
    # The sea has already drawn the lace. Only the excess can feed the drifting bubbles.
    # No edge (or away from it) gives exactly the original amount.
    extra = b.math("MAXIMUM", 0.0, b.math("SUBTRACT", foam, gin["Edge"]))
    b.put(gout[0], L._foam(b, extra, gin[0]))
    return ng


def _link(mat):
    """The link the foam goes into: the water's shader before the cut-away (whose box stays clear)."""
    from . import underwater
    out = underwater._own_output(mat.node_tree)
    if out is None or not out.inputs["Surface"].is_linked:
        return None
    ln = out.inputs["Surface"].links[0]
    if mat.get("fr_seacut") and ln.from_node.bl_idname == "ShaderNodeMixShader" and ln.from_node.inputs[1].is_linked:
        return ln.from_node.inputs[1].links[0]
    return ln


def attach(mat, name: str = NODE, made=None) -> None:
    """The foam's node in the sea's material (``name``, ``made()`` = another one's: ``ship_flood``)."""
    nt = mat.node_tree
    if nt is None or nt.nodes.get(name) is not None:
        return
    from . import underwater
    inside = nt.nodes.get(underwater.NODE) is not None
    if inside:
        underwater.detach(mat)                       # (it reads the water's shader: put back with the foam in it)
    ln = _link(mat)
    if ln is not None:
        here, to = ln.from_socket, ln.to_socket
        n = nt.nodes.new("ShaderNodeGroup")
        n.name, n.node_tree = name, (made or _foam_group)()
        if name == NODE and mat.get("fr_edge"):
            contact = next((node for node in nt.nodes if node.label == CONTACT), None)
            if contact is not None:
                nt.links.new(contact.outputs[0], n.inputs["Edge"])
        nt.links.new(here, n.inputs[0])
        nt.links.new(n.outputs[0], to)
    if inside:
        for sc in bpy.data.scenes:
            underwater.settings_changed(sc)


def detach(mat, name: str = NODE) -> None:
    """The water's own nodes as they were (before ``surroundings`` gives them new numbers)."""
    nt = getattr(mat, "node_tree", None)
    n = nt.nodes.get(name) if nt is not None else None
    if n is None:
        return
    if n.inputs[0].is_linked:
        here = n.inputs[0].links[0].from_socket
        for ln in list(n.outputs[0].links):
            nt.links.new(here, ln.to_socket)
    nt.nodes.remove(n)


# ---------------------------------------------------------------------------------------------------- wet parts, sand

WET = "FR wet"
WET_VERSION = 3                  # of its nodes (2, task 0934: the mark belongs to the part, ``fr_wet_way``)
WET_NODE = "fr_wet_node"
WET_ON = "fr_wet_on"             # on a material: it has the node (``materials.build_nodes`` puts it back)
REST = "fr_wet_rest"             # on a track link's mesh: where its points were made (its links go round; the sand stays on them)
SAND_DRY, SAND_WET = (0.50, 0.38, 0.235, 1.0), (0.20, 0.145, 0.085, 1.0)
INS = {"Colour": "Base Color", "Metallic": "Metallic", "Roughness": "Roughness", "Coat": "Coat Weight"}


def wet_group():
    """Colour, metallic, roughness and coat in, the same out where the part is wet or sandy (numbers on the part)."""
    ng = next((g for g in bpy.data.node_groups if g.library is None and g.get(TAG) == f"wet {WET_VERSION}"), None)
    if ng is not None:
        return ng
    from . import surroundings as S
    from .wading_machine import FILM, HIGH, SAND, WAY
    ng = live_made.made("node_groups", bpy.data.node_groups.new(WET, "ShaderNodeTree"))
    ng[TAG] = f"wet {WET_VERSION}"
    for io in ("INPUT", "OUTPUT"):
        for name in INS:
            ng.interface.new_socket(name, in_out=io, socket_type="NodeSocketColor" if name == "Colour" else "NodeSocketFloat")
    b = S._NB(ng)
    gin, gout = b.new("NodeGroupInput").outputs, b.new("NodeGroupOutput").inputs

    def own(name, socket="Fac"):
        # A library wheel is drawn as instances. The part that carries it owns the wet line.
        return b.new("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name=name).outputs[socket]

    def mix(f, x, y, colour=False):
        n = b.new("ShaderNodeMix", data_type="RGBA" if colour else "FLOAT")
        b.put(n.inputs[0], f)
        b.put(n.inputs[6 if colour else 2], x)
        b.put(n.inputs[7 if colour else 3], y)
        return n.outputs[2 if colour else 0]

    def noise(p, scale, detail):
        n = b.new("ShaderNodeTexNoise")
        b.put(n.inputs["Vector"], p)
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        return n.outputs["Fac"]
    film, high, sand = own(FILM), own(HIGH), own(SAND)
    P = b.new("ShaderNodeNewGeometry").outputs["Position"]
    here = b.new("ShaderNodeTexCoord").outputs["Object"]
    # the part's own places: a track's link is asked where it was made, its points run round the loop
    rest = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=REST).outputs["Vector"]
    made = b.math("GREATER_THAN", b.vec("LENGTH", rest), 1e-6)
    mine = b.vec("ADD", b.vec("SCALE", rest, scale=made), b.vec("SCALE", here, scale=b.math("SUBTRACT", 1.0, made)))
    way = own(WAY, "Vector")
    over = b.math("SUBTRACT", b.vec("DOT_PRODUCT", mine, way), high)                   # metres over the wet edge (own metres)
    flat = b.vec("MULTIPLY", P, (1.0, 1.0, 0.12))
    runs = noise(flat, 9.0, 3.0)                                                       # the edge runs down in tongues
    under = b.ramp(b.math("MULTIPLY_ADD", b.math("SUBTRACT", runs, 0.5), 0.5, over), -0.05, 0.03, 1.0, 0.0, smooth=True)
    patchy = noise(mine, 5.0, 4.0)                                                     # it dries in patches
    left = b.ramp(b.math("SUBTRACT", b.math("MULTIPLY", film, 1.25), patchy), 0.0, 0.3, smooth=True)
    left = b.math("MAXIMUM", left, b.math("GREATER_THAN", film, 0.97))
    wet = b.math("MULTIPLY", under, left)
    rough0 = gin["Roughness"]
    dull = b.ramp(rough0, 0.15, 0.8, 0.22, 0.5)                                        # a dull face gets darker than a glossy one
    dull = b.math("MULTIPLY", dull, b.math("SUBTRACT", 1.0, b.math("MULTIPLY", gin["Metallic"], 0.7)))
    dark = b.math("SUBTRACT", 1.0, b.math("MULTIPLY", wet, dull))
    shade = b.new("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    shade.inputs[0].default_value = 1.0
    b.put(shade.inputs[6], gin["Colour"])
    b.put(shade.inputs[7], b.comb(dark, dark, dark))
    col = shade.outputs[2]
    rough = mix(b.math("MULTIPLY", wet, 0.85), rough0, 0.06)
    metal, coat = gin["Metallic"], b.math("MAXIMUM", gin["Coat"], b.math("MULTIPLY", wet, 0.5))
    # sand: caked in clods, thick where little rubs it off, thin on what looks up
    who = b.new("ShaderNodeObjectInfo").outputs["Random"]
    q = b.vec("ADD", mine, b.vec("SCALE", (37.0, 17.0, 29.0), scale=who))
    clod = b.math("ADD", b.math("MULTIPLY", noise(q, 7.0, 5.0), 0.65), b.math("MULTIPLY", noise(q, 45.0, 3.0), 0.35))
    cover = b.ramp(b.math("ADD", clod, b.math("MULTIPLY", sand, 0.62)), 0.70, 0.78, smooth=True)
    cover = b.math("MULTIPLY", cover, b.math("GREATER_THAN", sand, 0.001))
    grain = b.ramp(noise(q, 260.0, 2.0), 0.3, 0.7, 0.82, 1.12)
    tone = mix(b.math("MAXIMUM", wet, 0.0), SAND_DRY, SAND_WET, colour=True)
    speck = b.new("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    speck.inputs[0].default_value = 1.0
    b.put(speck.inputs[6], tone)
    b.put(speck.inputs[7], b.comb(grain, grain, grain))
    col = mix(cover, col, speck.outputs[2], colour=True)
    b.put(gout["Colour"], col)
    b.put(gout["Metallic"], mix(cover, metal, 0.0))
    b.put(gout["Roughness"], mix(cover, rough, mix(wet, 0.95, 0.45)))
    b.put(gout["Coat"], mix(cover, coat, 0.0))
    return ng


def wet_wire(mat) -> bool:
    """The node before the material's BSDF (once). A Blender material of the user's own keeps its nodes."""
    nt = mat.node_tree if mat is not None else None
    if nt is None or mat.library is not None or mat.get("fr_material") == "blender_material":
        return False
    bsdf = next((x for x in nt.nodes if x.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    if bsdf is None:
        return False
    mat[WET_ON] = True
    n = nt.nodes.get(WET_NODE)
    if n is not None:
        if n.node_tree is None or n.node_tree.get(TAG) != f"wet {WET_VERSION}":          # (of a film built before)
            n.node_tree = wet_group()
        return True
    n = nt.nodes.new("ShaderNodeGroup")
    n.node_tree = wet_group()
    n.name = WET_NODE
    n.location = (180, -620)
    for mine, theirs in INS.items():
        s = bsdf.inputs[theirs]
        if s.is_linked:
            nt.links.new(s.links[0].from_socket, n.inputs[mine])
        else:
            n.inputs[mine].default_value = s.default_value
        nt.links.new(n.outputs[mine], s)
    return True


def wet_unwire(mat) -> None:
    """The node out again: the look exactly as it was."""
    if WET_ON in mat:
        del mat[WET_ON]
    nt = mat.node_tree
    n = nt.nodes.get(WET_NODE) if nt is not None else None
    if n is None:
        return
    for mine in INS:
        src = n.inputs[mine]
        for link in list(n.outputs[mine].links):
            to = link.to_socket
            if src.is_linked:
                nt.links.new(src.links[0].from_socket, to)
            else:
                nt.links.remove(link)
                to.default_value = src.default_value
    nt.nodes.remove(n)


def wet_unwire_all() -> None:
    for m in bpy.data.materials:
        if m.library is None and m.get(WET_ON):
            wet_unwire(m)
    for me in bpy.data.meshes:
        a = me.attributes.get(REST) if me.library is None else None
        if a is not None:
            me.attributes.remove(a)
    for ng in [g for g in bpy.data.node_groups if g.library is None and str(g.get(TAG, "")).startswith("wet ") and not g.users]:
        bpy.data.node_groups.remove(ng)


def remember_rest(me) -> None:
    """Where a mesh's points were made, on its points: sand stays on a track's link while the track runs."""
    import numpy as np
    if me.library is not None or me.attributes.get(REST) is not None:
        return
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    a = me.attributes.new(REST, "FLOAT_VECTOR", "POINT")
    a.data.foreach_set("vector", co)
