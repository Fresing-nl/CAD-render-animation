from t_util import *
import bpy, live, scenes
def Zs():
    a = np.zeros(len(bpy.data.objects[live.NAME].data.vertices) * 3, "f"); bpy.data.objects[live.NAME].data.attributes["position"].data.foreach_get("vector", a)
    return a.reshape(-1, 3)[:, 2].copy()
def full():
    """everything that is drawn, as bytes"""
    me = bpy.data.objects[live.NAME].data; so = bpy.data.objects[live.SPRAY].data; out = [Zs().tobytes()]
    for n, k, w in (("fr_foam", 1, "value"), ("fr_stir", 1, "value"), ("fr_depth", 1, "value"), ("fr_mix", 1, "value"), ("fr_c1", 2, "vector"), ("fr_c2", 2, "vector")):
        a = np.zeros(len(me.vertices) * k, "f"); me.attributes[n].data.foreach_get(w, a); out.append(a.tobytes())
    a = np.zeros(len(so.vertices) * 3, "f"); len(so.vertices) and so.attributes["position"].data.foreach_get("vector", a); out.append(a.tobytes())
    return out
NAMES = ("z", "foam", "stir", "depth", "mix", "c1", "c2", "spray")
def differ(a, b): return [n for n, x, y in zip(NAMES, a, b) if x != y]
