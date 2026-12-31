"""Run with bpy Python and a scratch folder. Compare with the 1017l render.
A 5 by 4 rack in a central render border, no resizing of sample pixels.
"""
import math
from pathlib import Path
import sys
import time

from render import bpy, cab, cab_surface, finish, Image, KEYS, np, original, render, studio


def value(p):
    v = getattr(p, "default_value", None)
    return tuple(v) if hasattr(v, "__len__") and not isinstance(v, str) else v


def graph(mat):
    nodes = list(mat.node_tree.nodes)
    return [(n.bl_idname, n.label, tuple(getattr(n, k, None) for k in (
                "operation", "data_type", "use_clamp", "noise_dimensions", "feature", "attribute_name",
                "attribute_type", "interpolation_type")),
             [(p.identifier, value(p),
               [(nodes.index(link.from_node), link.from_socket.identifier) for link in p.links])
              for p in n.inputs]) for n in nodes]


def rack(s, width, cm, degrees, passes):
    # The field is 200 mm wide at 30 cm (192 mm for 3840) so a 1 mm
    # camera slide is an exact number of pixels in both frames.
    scale = (8 if width == 1600 else 20)*30/cm
    angle = math.radians(degrees)
    r = s.render
    r.resolution_x, r.resolution_y = width, width*9//16
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x = .5-400/width, .5+400/width
    r.border_min_y, r.border_max_y = .5-144/r.resolution_y, .5+144/r.resolution_y
    s.camera.data.type = "ORTHO"
    s.camera.data.ortho_scale = width / (scale*1000)
    s.camera.location = (0, 0, cm/100)
    for i, key in enumerate(KEYS):
        mesh = bpy.data.meshes.new(key)
        pos, cut = [], []
        for u, v in [(-80, -36), (80, -36), (80, 36), (-80, 36)]:
            x = ((i%5-2)*160 + u)/(scale*1000)
            y = ((1.5-i//5)*72 + v)/(scale*1000)
            pos.append((x, y, y*math.tan(angle)))
            cut.append((.048 + u/(scale*1000), .006 + v/(scale*1000*math.cos(angle)), .012))
        mesh.from_pydata(pos, [], [(0, 1, 2, 3)])
        mesh.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.array(cut, "f").ravel())
        for module in passes:
            mesh.materials.append(finish(key, module, 1/scale))
        s.collection.objects.link(bpy.data.objects.new(key, mesh))
    return round(scale)


def compare(a, b, step):
    delta, contrast, bias = [], [], []
    for i in range(len(KEYS)):
        x, y = 160*(i%5)+step+4, 72*(i//5)+4
        p = a[y:y+64, x:x+152-step]
        q = b[y:y+64, x-step:x+152-step*2]
        delta.append(abs(p-q).mean())
        contrast.append(p.mean(axis=2).std())
        bias.append(abs(p.mean(axis=(0, 1))-q.mean(axis=(0, 1))).max())
    return np.round([np.mean(delta), max(delta), min(contrast), max(bias)], 3)


def picture(s, file, index, shift):
    for ob in s.objects:
        if ob.type == "MESH":
            ob.data.polygons[0].material_index = index
            ob.data.update()
    s.camera.location.x = shift
    cpu = time.process_time()
    wall = render(s, file)
    return np.array(Image.open(file).convert("RGB"), float), (wall, time.process_time()-cpu)


def bench(folder, old):
    s = studio(10)
    rack(s, 1600, 30, 0, [old, cab_surface])
    times = [[], []]
    for i in [0, 1] + [1, 0, 0, 1]*4:
        _, pair = picture(s, folder / f"speed{i}.png", i, 0)
        times[i].append(pair)
        print("seconds", i, pair, flush=True)
    medians = [np.median(t[1:], axis=0) for t in times]
    print("medians (wall, CPU)", medians, "ratio", medians[1]/medians[0], flush=True)


def checks(folder, old):
    s = studio(1)
    same = []
    for key in cab.BOOK:
        if key[4:] not in KEYS:
            a, b = [finish(key[4:], mod, .125) for mod in (old, cab_surface)]
            assert graph(a) == graph(b), key
            same.append(key)
    print("Unchanged", len(same), flush=True)
    for cm in [300, 30, 10]:
        for width in [1600, 3840]:
            for degrees in ([0] if cm == 300 else [0, 20, 70]):
                s = studio(8)
                far = cm == 300
                step = rack(s, width, cm, degrees, [cab_surface, old] if far else [cab_surface])
                label = f"{cm}-{width}-{degrees}"
                a, _ = picture(s, folder / (label+"a.png"), 0, 0)
                b, _ = picture(s, folder / (label+"b.png"), int(far), 0 if far else .001)
                print("case", label, a.shape, compare(a, b, 0 if far else step), flush=True)


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    old = original()
    (bench if "--bench" in sys.argv else checks)(folder, old)
