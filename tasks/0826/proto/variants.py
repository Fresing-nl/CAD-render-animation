"""Variants from one model: python variants.py <out folder> <cell> … (cells: names below). One picture each, for one sheet."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
out, cells = sys.argv[1], sys.argv[2:]
sys.argv = ["x", "none", "x"]
import bpy, numpy as np
from mathutils import Matrix, Vector
import scene, looks, lamps, van, truck, pictures as P
from kit import rbox

NIGHT = ("beacon",)


def load(S):
    """Two euro pallets with cartons and a wrapped one."""
    r = np.random.default_rng(4); o = []
    for x in (-3.0, -4.05):
        for q in (-.33, 0, .33): o.append(rbox("PALLET", "wood", (.8, .10, .10), (x, q, .72), .004, 1))
        for q in np.linspace(-.52, .52, 7): o.append(rbox("PALLET", "wood", (.8, .13, .022), (x, q, .785), .003, 1))
        for i in range(2):
            for j in range(3):
                for k in range(2 if x < -4 else 3):
                    o.append(rbox("CARTON", "carton", (.375, .375, .30), (x - .195 + .39 * i, -.39 + .39 * j, .95 + .305 * k), .006, 1))
                    o.append(rbox("CARTON TAPE", "tape", (.377, .05, .302), (x - .195 + .39 * i, -.39 + .39 * j, .95 + .305 * k), .006, 1))
    return o


def lettering(root, side, text, size, x, z, y0, mat):
    c = bpy.data.curves.new(text, "FONT"); c.body, c.size, c.align_x, c.extrude = text, size, "CENTER", .0
    ob = bpy.data.objects.new(text, c); bpy.context.scene.collection.objects.link(ob); ob.parent = root
    R = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))).to_4x4() if side < 0 else Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).to_4x4()
    ob.matrix_basis = Matrix.Translation((x, side * y0, z)) @ R
    ob.matrix_basis = Matrix.Translation((x, side * 3, z)) @ R
    # as a sticker: cut fine, every point laid on the skin
    import bmesh
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(4):
        long = [e for e in bm.edges if e.calc_length() > .04]
        if long: bmesh.ops.subdivide_edges(bm, edges=long, cuts=1); bmesh.ops.triangulate(bm, faces=bm.faces)
    body = next(o for o in root.children if o.name.endswith("body"))
    for v in bm.verts:
        p = ob.matrix_basis @ v.co
        ok, q, n, _ = body.ray_cast((p.x, side * 3, p.z), (0, -side, 0))
        v.co = (p.x, (q.y if ok else side * y0) + side * .0015, p.z)
    bm.to_mesh(me); bm.free(); bpy.data.objects.remove(ob)
    ob = bpy.data.objects.new(text, me); bpy.context.scene.collection.objects.link(ob); ob.parent = root
    me.materials.clear(); me.materials.append(looks.material(mat)); return ob


def cell(name):
    looks.OPT["dirt"], looks.BODY["dirt"] = True, .25
    sc = scene.reset(); scene.studio(sc)
    looks.PLAIN.update(carton=((.42, .27, .14), .85, 0, 0), tape=((.50, .36, .20), .3, 0, .2))
    eye, to, l = (6.6, 5.4, 1.8), (-1.95, 0, 1.12), 52
    if name == "clean": looks.BODY["dirt"] = 0.0; r = P.vehicle("van", paint="blue")
    if name == "dirty": looks.BODY["dirt"] = 1.9; r = P.vehicle("van", paint="blue")
    if name == "colour": r = P.vehicle("van", paint="yellow")
    if name == "company":
        r = P.vehicle("van", paint="white")
        lettering(r, 1, "Port & Quay", .34, -3.2, 1.46, 1.04, "logo"); lettering(r, 1, "example.com", .15, -3.2, 1.22, 1.04, "logo2")
    if name == "doors":
        r = P.vehicle("van", paint="white", opened=1.0, extra=load); eye, to, l = (-10.2, -5.0, 1.9), (-2.9, -.25, 1.2), 48
    if name == "beacon":
        scene.studio(sc)
        for n in sc.world.node_tree.nodes:
            if n.bl_idname == "ShaderNodeTexSky": n.sun_elevation, n.sun_disc = math.radians(-1.5), False
            if n.bl_idname == "ShaderNodeBackground": n.inputs["Strength"].default_value = .8
        sc.view_settings.exposure = .6
        r = P.lit("van", "WORKING", "orange", light_bar_on=True)
    if name == "day_tractor": r = P.vehicle("truck", paint="white", cab="day"); eye, to, l = (7.6, 6.4, 1.9), (-1.75, 0, 1.75), 30
    if name == "high_tractor": r = P.vehicle("truck", paint="green", cab="high"); eye, to, l = (7.6, 6.4, 1.9), (-1.75, 0, 1.75), 30
    if name == "box_truck":
        r = P.vehicle("truck", paint="red", cab="day", body="box"); eye, to, l = (9.2, 7.8, 2.0), (-3.0, 0, 1.7), 32
        lettering(r, 1, "Port & Quay Services", .52, -4.2, 2.3, 1.40, "logo") if False else None
    scene.put(r, 0, 0, 0, 0)
    scene.camera(sc, eye, to, l)
    print("CELL", name, round(scene.render(sc, os.path.join(out, name + ".png"), 1080, 675, 32), 1), flush=True)


for c in cells: cell(c)
