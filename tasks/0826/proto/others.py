"""Way C: finished models from others – loaded from outside the repository (never committed). Prototype, task 0826."""
import math, os
import bpy
import numpy as np
from mathutils import Matrix, Vector
C = os.environ.get("V_OTHERS", "/home/user")
FILES = {"van": ("khronosgroup/gltf-sample-assets/Models/CesiumMilkTruck/glTF-Binary/CesiumMilkTruck.glb", 5.95),       # CC BY 4.0, Cesium's logo on it
         "truck": ("kenneynl/starter-kit-racing/models/vehicle-truck-red.glb", 4.9)}                                      # CC0


def load(name):
    """The model with its nose along +x, its front axle's place at 0, as long as ours, wheels on the ground."""
    path, length = FILES[name]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(C, path))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new: o.animation_data_clear()
    if name == "van":                                    # Cesium's logo is a trademark: painted white, in this scene only
        for im in {n.image for o in new if o.type == "MESH" for m in o.data.materials if m for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}:
            w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h, w, 4)
            Y, X = np.mgrid[0:h, 0:w]
            for x, y, r in ((275, 104, 71), (318, 434, 72), (87, 625, 88), (485, 637, 72)):
                px[np.hypot(X * 800 / w - x, 800 - Y * 800 / h - y) < r] = 1
            im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
    bpy.context.view_layer.update()
    P = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in [v.co for v in o.data.vertices]]
    lo, hi = [min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)]
    size = [hi[i] - lo[i] for i in range(3)]
    along = 0 if size[0] > size[1] else 1
    s = length / size[along]
    turn = {"van": 180, "truck": 90}[name]
    M = Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(s, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
    root = bpy.data.objects.new("other " + name, None); bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            w = o.matrix_world.copy(); o.parent = root; o.matrix_parent_inverse = Matrix(); o.matrix_basis = Matrix.Translation((-length * .33, 0, 0)) @ M @ w
    n = 0
    for o in new:
        if o.type == "MESH": o.data.calc_loop_triangles(); n += len(o.data.loop_triangles)
    print("other", name, n, "triangles", [round(v * s, 2) for v in size])
    return root
