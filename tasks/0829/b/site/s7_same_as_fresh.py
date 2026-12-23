"""0630b / 0624 / 0622: after a random row of changes on the site, is what stands the same as the same settings built
from nothing? (parts' points in the world, the doors' own models, the cranes)"""
from common import *
import random, copy
def world(sc):
    bpy.context.view_layer.update(); out = {}
    for ob in sc.objects:
        k = ob.get("fr_ws_part"); root = ob
        while root.parent: root = root.parent
        if not k and not str(root.name).startswith("Workshop"): continue
        if ob.type != "MESH": continue
        c = np.array([ob.matrix_world @ v.co for v in ob.data.vertices]) if len(ob.data.vertices) < 20000 else np.zeros((0, 3))
        if not len(c): continue
        key = str(k) if k else "model " + ob.name.split(".0")[0] + f" #{len(c)}"
        out.setdefault(key, []).append((round(float(c[:, 0].mean()), 2), round(float(c[:, 1].mean()), 2), round(float(c[:, 2].min()), 2), round(float(c[:, 2].max()), 2)))
    return {k: sorted(v) for k, v in out.items()}
def near(a, b): return len(a) == len(b) and all(max(abs(p - q) for p, q in zip(x, y)) < 0.03 for x, y in zip(a, b))
def go(seed):
    R = random.Random(seed); sc = scene(); hills(sc); log = []
    MC = mod("maker_cranes")
    def b(): return R.choice(MS.buildings(sc)).id
    ops = [("add", lambda: MS.add(sc, R.choice(["shed", "store", "hall", "office"]), R.uniform(-50, 50), R.uniform(-50, 50), R.choice([0, 30., 90.]))),
        ("move", lambda: MS.move(sc, b(), R.uniform(-20, 20), R.uniform(-20, 20), R.choice([0, 45., 90.]))), ("remove", lambda: MS.remove(sc, b())),
        ("level", lambda: MS.set_level(sc, b(), R.uniform(-1, 3))), ("fit", lambda: MS.fit(sc, b())),
        ("mezz", lambda: MW.add_mezzanine(sc, **__import__("fresing_render.core.workshop_mezz", fromlist=["x"]).along_wall(MW.get(sc), R.choice(MW.get(sc).rooms).id, "front"))),
        ("yard", lambda: MS.draw_yard(sc, [(0, -40), (20, -40), (20, -20), (0, -20)], "concrete"))]
    MS.add(sc, "hall", 0., 0.); MS.add(sc, "store", 35., 10.)
    for _ in range(9):
        k, f = R.choice(ops)
        try: f(); log.append(k)
        except (*MS.ERRORS, IndexError, TypeError) as e: log.append(f"({k}: {type(e).__name__} {str(e)[:60]})")
    ws = MW.get(sc)
    if ws is None: return print(seed, log, "nothing left")
    a = world(sc); data = copy.deepcopy(W.to_data(ws)); MW.new_from(sc, W.from_data(data)); c = world(sc)
    d = [k for k in sorted(set(a) | set(c)) if not near(a.get(k, []), c.get(k, []))]
    print(seed, log, f"{len(a)} kinds of parts,", "SAME" if not d else f"DIFFERENT {len(d)}: " + "; ".join(f"{k}: {a.get(k)} fresh {c.get(k)}" for k in d[:4])[:700], flush=True)
t0 = time.time()
for seed in range(int(sys.argv[1]), int(sys.argv[2])):
    if time.time() - t0 < 50: go(seed)
