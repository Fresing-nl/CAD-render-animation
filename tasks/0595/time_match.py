"""Study 0595: the model update's part matching (reimport.match) on two revisions' trees, timed; and the same pairing
done by an id the add-in would send (here the occurrence path, standing in for a stable id)."""
import json, sys, time
import bpy  # noqa: F401  (mathutils)
from mathutils import Vector, Matrix
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", ".."))
from fresing_render.blender import reimport, build


class Ob:
    def __init__(self, name, par):
        self.name, self.par = name, par


reimport.build.logical_parent = lambda o: o.par


def recs(cache):
    t = json.load(open(f"{cache}/tree.json"))
    nodes = t["nodes"]
    W = [None] * len(nodes); inst = [None] * len(nodes); names = [None] * len(nodes)
    out = []
    obs = [None] * len(nodes)
    for i, n in enumerate(nodes):
        obs[i] = Ob(cache + n["uid"], obs[n["parent"]] if n["parent"] >= 0 else None)
        m = Matrix(n["matrix"]); p = n["parent"]
        W[i] = m if p < 0 else W[p] @ m
        inst[i] = () if p < 0 else inst[p] + (n["instance"],)
        names[i] = () if p < 0 else names[p] + (reimport._norm(n["name"]),)
        if p < 0:
            continue
        out.append({"ob": obs[i], "uid": n["uid"], "shape": (n["mesh"],), "kind": n["kind"],
                    "key_a": inst[i] if all(inst[i]) else None, "made": False, "made_self": False, "merged": False,
                    "key_b": names[i], "leaf": reimport._norm(n["name"]), "pos": W[i].translation.copy(),
                    "centre": W[i].translation.copy()})
    return out


a, b = recs(sys.argv[1]), recs(sys.argv[2])
t0 = time.time(); pairs = reimport.match(a, b); t1 = time.time()
ida = {r["uid"]: r for r in a}
t2 = time.time(); byid = [(ida[r["uid"]], r) for r in b if r["uid"] in ida]; t3 = time.time()
print(json.dumps({"records": [len(a), len(b)], "match_s": round(t1 - t0, 2), "pairs": len(pairs),
                  "by_id_s": round(t3 - t2, 3), "pairs_by_id": len(byid)}))
