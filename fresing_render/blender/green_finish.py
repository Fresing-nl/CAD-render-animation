"""Small-scale surface detail for Real place, kept off the shared 0818 materials."""
import bpy
import numpy as np

from . import maker_scatter as MS


def _finish(original, name, veins):
    bark = name.startswith("bark") and name != "bark_green"
    moss = name == "moss_tip"
    if not (bark or moss or veins):
        return original
    key = original.name.replace("FR plant ", "FR green ")
    found = bpy.data.materials.get(key)
    if found:
        return found
    mat = original.copy()
    mat.name = key
    t = MS._Tree(mat.node_tree)
    shader = next(n for n in t.N if n.type == "BSDF_PRINCIPLED")
    col = shader.inputs["Base Color"]
    colour = col.links[0].from_socket
    if veins:
        # The close blade's corner coordinates run from -1 to 1 across
        # and zero to one along. Both faces get the same vein pattern.
        uv = MS._attribute(t, "fr_blade", "GEOMETRY", "Vector")
        x, y = t.n("ShaderNodeSeparateXYZ", {0: uv}).outputs[:2]
        x = t.math("ABSOLUTE", x)
        mid = t.math("LESS_THAN", x, .033)
        w = t.math("SUBTRACT", y, t.math("MULTIPLY", x, .134))
        ribs = t.math("LESS_THAN", t.math("FRACT", t.math("MULTIPLY", w, 7)), .069)
        height = t.math("MAXIMUM", mid, t.math("MULTIPLY", ribs, .75))
        colour = MS._mix_colour(t, t.math("MULTIPLY", height, .52), colour, (.31, .39, .096))
        distance = .00026
    else:
        pos = t.n("ShaderNodeTexCoord").outputs["Object"]
        scale = (190.,)*3 if moss else (46., 46., 9.)
        p = t.out(t.n("ShaderNodeVectorMath", {0: pos, 1: scale}, operation="MULTIPLY"))
        height = t.out(t.n("ShaderNodeTexNoise", {"Vector": p, "Scale": 1.4, "Detail": 5., "Roughness": .67}))
        k = t.out(t.n("ShaderNodeMapRange", {"Value": height, "From Min": .29, "From Max": .68,
                                             "To Min": .37, "To Max": 1.57}))
        colour = t.out(t.n("ShaderNodeVectorMath", {0: colour, "Scale": k}, operation="SCALE"))
        distance = .002 if moss else .008
    t.L.new(colour, col)
    bump = t.n("ShaderNodeBump", {"Height": height, "Distance": distance, "Strength": .54})
    t.L.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return mat


def fill(me, buf, season):
    MS._fill(me, buf, season=season)
    if ":FAR:" in me[MS.SHAPE_KEY]:
        return
    names = sorted({m for f, m, u in buf._f})
    leaf = {"leaf_holly", "leaf_box", "leaf_laurel", "leaf_ivy", "leaf_nettle", "leaf_fallen", "leaf_bramble"}
    if any(n.startswith("leaf_") for n in names):
        # Folded leaves have four vertices per row, right, rib, rib, left.
        mesh_points = buf.verts()
        wing = np.zeros(len(mesh_points), np.float32)
        # The lighter canopy uses five left/right pairs and a common tip.
        # Check the topology before interpreting another generator's faces.
        for faces, material, _ in buf._f:
            if not material.startswith("leaf_") or faces.shape[1] != 4 or len(faces) % 4:
                continue
            base = faces[::4, :1]
            if not np.array_equal(faces, (base[:, None]+np.arange(0, 8, 2)[None, :, None]
                                          + [0, 1, 3, 2]).reshape(-1, 4)):
                continue
            right = base+np.arange(0, 10, 2)
            half = .5*np.linalg.norm(mesh_points[right]-mesh_points[right+1], axis=2)
            wing[right], wing[right+1] = half, -half
        for (faces, material, _), uv in zip(buf._f, getattr(buf, "_uv", ())):
            if material.startswith("leaf_") and np.isin(uv[:, 0], (-1, 0, 1)).all():
                ids = faces.ravel()
                side = uv[:, 0].astype(int)
                wing[ids] = side*np.linalg.norm(mesh_points[ids]-mesh_points[ids+side], axis=1)
        attr = me.attributes.get("fr_wing") or me.attributes.new("fr_wing", "FLOAT", "POINT")
        attr.data.foreach_set("value", wing)
    veins = hasattr(buf, "corners") and bool(leaf.intersection(names))
    if veins:
        uv = buf.corners()
        attr = me.attributes.get("fr_blade") or me.attributes.new("fr_blade", "FLOAT_VECTOR", "CORNER")
        attr.data.foreach_set("vector", np.column_stack((uv, np.zeros(len(uv), np.float32))).ravel())
    for i, name in enumerate(names):
        me.materials[i] = _finish(me.materials[i], name, veins and name in leaf)
