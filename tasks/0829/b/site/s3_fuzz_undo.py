"""Random tools of Places after each other in a REAL Blender (background), every step undone and redone, then saved and
opened. blender -b --factory-startup --python s3_fuzz_undo.py -- <seed> <steps>   (prints one line per difference)"""
import os, sys, random, hashlib, json, tempfile, traceback, time
A = sys.argv[sys.argv.index("--") + 1:]; SEED, N = int(A[0]), int(A[1])
ONLY = A[2].split(",") if len(A) > 2 else None
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, *[".."] * 4))
sys.path[:0] = [REPO]
os.environ.update(FRESING_NO_WELCOME="1", FRESING_NO_USAGE="1")
import bpy, numpy as np, importlib
import fresing_render
fresing_render.register()
def mod(n): return importlib.import_module("fresing_render.blender." + n)
from fresing_render.core import workshop as W, workshop_site as S
MS, MT, MW, D, MR, MP, MWA = map(mod, ("maker_site", "maker_terrain", "maker_workshop", "ground_drag", "maker_roads",
                                       "maker_scatter", "maker_water"))
OT, OP, OR, OWA = map(mod, ("ops_maker_terrain", "ops_maker_scatter", "ops_maker_roads", "ops_maker_water"))
build, surroundings, world = mod("build"), mod("surroundings"), mod("world")
def sc(): return bpy.context.scene
def h(b): return hashlib.md5(b).hexdigest()[:8]
def co(me):
    a = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", a); return np.round(a.astype(float), 3) + 0.0
def sig():
    s = sc(); t = MT.current(s); out = {}
    if t is not None:
        out["ground"] = h(np.round(t.base.astype(float), 4).tobytes()); out["paint"] = h(np.round(t.paint.astype(float), 3).tobytes())
        out["stamps"] = h(json.dumps(sorted(json.dumps(x.to_data(), sort_keys=True, default=float) for x in t.stamps)).encode())
        out["slots"] = str([(x.kind, x.look) if hasattr(x, "look") else x.kind for x in t.slots])
        for ob in MT.tiles(s): out["tile " + ob.name.split(".")[0]] = h(co(ob.data).tobytes())
        for l in MP.layers(s):
            ob = MP.layer_object(s, l.id); out[f"plants {l.id}"] = (l.kind, len(ob.data.vertices) if ob else None, h(co(ob.data).tobytes()) if ob else None)
        for ob in MR.ribbons(s): out["road " + str(ob[MR.TAG])] = h(co(ob.data).tobytes())
        for k, ob in MWA.objects(s).items(): out[f"water {k}"] = h(co(ob.data).tobytes())
    ws = MW.get(s)
    out["workshop"] = h(json.dumps(W.to_data(ws), sort_keys=True, default=float).encode()) if ws else None
    for ob in s.objects:
        if ob.get("fr_ws_part"): out["part " + str(ob["fr_ws_part"])] = (h(co(ob.data).tobytes()) if ob.type == "MESH" else "", tuple(round(v, 3) for v in ob.matrix_world.translation))
        if ob.get("fr_prop") or ob.get("fr_is_root") or build.is_root(ob) if hasattr(build, "is_root") else ob.get("fr_prop"):
            out["thing " + ob.name] = tuple(round(v, 3) for r in ob.matrix_basis for v in r)
    out["bg"] = (s.fresing.background, s.fresing.floor)
    # nothing may point at a datablock that is gone
    for ob in s.objects:
        if ob.type == "MESH" and ob.data and bpy.data.meshes.get(ob.data.name) != ob.data: out["dangling " + ob.name] = 1
    return out
def truth():
    """What stands against the settings: the drawn tiles = the terrain's numbers, stamps = the workshop's."""
    s = sc(); t = MT.current(s); bad = []
    if t is None: return bad
    want = {b.stamp_id for b in MS.buildings(s)} | {f"yard {y['id']}" for y in MS.yards(s)}
    have = {x.id for x in t.stamps if x.KIND in ("building", "yard")}
    if want != have: bad.append(f"stamps {sorted(have)} but workshop {sorted(want)}")
    ids = {str(o[MR.TAG]) for o in MR.ribbons(s)}; rs = {r.id for r in MR.roads(s) if r.surface == "ribbon"}
    if ids != rs: bad.append(f"ribbons {sorted(ids)} roads {sorted(rs)}")
    for l in MP.layers(s):
        ob = MP.layer_object(s, l.id)
        if l.kind != "grass" and ob and MP.count(s, l.id) != len(ob.data.vertices): bad.append(f"plants {l.id}: {MP.count(s, l.id)} worked out, {len(ob.data.vertices)} drawn")
    for ob in MT.tiles(s):
        c = co(ob.data).reshape(-1, 3)[::97] + np.array(ob.matrix_world.translation)
        d = np.abs(np.asarray(t.height(c[:, 0], c[:, 1])) - c[:, 2]).max() if len(c) else 0
        if d > 0.004 or not len(c): bad.append(f"{ob.name}: drawn {d:.3f} m off / {len(c)} points")
    return bad
R = random.Random(SEED)
def xy(r=45): return R.uniform(-r, r), R.uniform(-r, r)
def anyb(): 
    b = MS.buildings(sc()); return R.choice(b).id if b else None
def machine():
    root = bpy.data.objects.new("Machine", None); sc().collection.objects.link(root)
    me = bpy.data.meshes.new("box"); me.from_pydata([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (0, 2)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = bpy.data.objects.new("Box", me); sc().collection.objects.link(ob); ob.parent = root
    for o, k, n in ((root, "asm", "Machine"), (ob, "part", "Box")): o[build.PROP_KIND] = k; o[build.PROP_NAME] = n
    root[build.PROP_ROOT] = True; mod("panel_cache").drop(); bpy.context.view_layer.update()
def dab():
    p, q = xy(), xy(); OT.brush_stroke(sc(), [p, q], R.choice(["raise", "lower", "smooth", "flatten"]), R.uniform(3, 12), R.uniform(.2, 1)); return p, q
def road():
    p = [xy(55) for _ in range(R.randint(2, 4))]; return OR.draw(sc(), R.choice(["yard", "lane", "country", "street", "gravel", "farm"]), p)
def roaddrag():
    r = R.choice(MR.roads(sc())); i = R.randrange(len(r.points)); OR.shift(sc(), r.id, i, xy(55)); return r.id, i
def plants():
    l = MP.add_layer(sc(), R.choice(["bush", "broadleaf", "conifer", "boulder", "stones", "grass"])); OP.plants_stroke(sc(), l.id, [xy(), xy()], 12.0, 0.7); return l.id
def pstroke():
    l = R.choice(MP.layers(sc())); OP.plants_stroke(sc(), l.id, [xy(), xy()], 9.0, 0.6, erase=R.random() < .4); return l.id
def prop():
    p = surroundings.add_prop(sc(), R.choice(["IBC", "PALLET", "CONTAINER"])); bpy.context.view_layer.update(); D.drag_to(sc(), [p], *xy(), R.choice(["", "follow"]) if False else ""); return p.name
def things(): return [o for o in sc().objects if o.get("fr_prop")] + [r for r in build.model_roots(sc()) if r.name == "Machine"]
def drag():
    o = R.choice(things()); p = xy(); D.drag_to(sc(), [o], *p, turn=R.choice([0, 30.0])); return o.name, p
def yard():
    x, y = xy(); a, b = R.uniform(6, 20), R.uniform(6, 20); return MS.draw_yard(sc(), [(x, y), (x + a, y), (x + a, y + b), (x, y + b)], R.choice(["asphalt", "concrete", "gravel"]))
OPS = {"dab": dab, "building": lambda: MS.add(sc(), R.choice(["shed", "store", "hall", "office"]), *xy(), R.choice([0, 25, 90.])),
 "move": lambda: MS.move(sc(), anyb(), R.uniform(-15, 15), R.uniform(-15, 15), R.choice([0, 0, 40.])), "bremove": lambda: MS.remove(sc(), anyb()),
 "level": lambda: MS.set_level(sc(), anyb(), R.uniform(-1, 2)), "yard": yard, "yremove": lambda: MS.remove_yard(sc(), R.choice(MS.yards(sc()))["id"]),
 "road": road, "roaddrag": roaddrag, "roadremove": lambda: OR.remove(sc(), R.choice(MR.roads(sc())).id), "plants": plants, "pstroke": pstroke,
 "premove": lambda: MP.remove_layer(sc(), R.choice(MP.layers(sc())).id), "prop": prop, "drag": drag, "grow": lambda: MT.grow(sc(), 16.0),
 "hills": lambda: MT.hills(sc(), R.uniform(1, 5), 50.0, R.randint(1, 9), 15.0), "fitpad": lambda: MT.fit_pad(sc()), "slot": lambda: MT.set_kind(sc(), R.randrange(4), R.choice(["grass", "sand", "gravel", "asphalt"])),
 "pond": lambda: OWA.draw_pond(sc(), [(-30, -30), (-20, -32), (-18, -22), (-29, -20)]), "wsremove": lambda: MW.remove(sc()) if MW.get(sc()) else 1 / 0,
 "terrainremove": lambda: MT.remove(sc()) if R.random() < .3 else 1 / 0, "terrain": lambda: MT.make(sc(), 110., 110., .5) if MT.current(sc()) is None else 1 / 0}
def push(m): bpy.ops.ed.undo_push(message=m)
def diff(a, b): return [k for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]
mod("workspaces").use_all(sc()); machine(); MT.make(sc(), 110.0, 110.0, 0.5); push("start")
log, sigs, FAIL, T0 = ["start"], [sig()], 0, time.time()
def fail(what):
    global FAIL; FAIL += 1; print("DIFF", what, flush=True)
while len(log) <= N and time.time() - T0 < 45:
    k = R.choice([o for o in OPS if not ONLY or o in ONLY])
    before = sig()
    try: got = OPS[k]()
    except (ZeroDivisionError, IndexError, *MS.ERRORS) as e:
        d = diff(before, sig())
        if d: fail(f"{k} refused ({type(e).__name__}: {e}) but changed {d[:6]} after {log}")
        continue
    except Exception as e:
        if anyb() is None and k in ("move", "level", "bremove"): continue
        fail(f"{k} raised {type(e).__name__}: {e} after {log}"); traceback.print_exc(limit=-4); push("err " + k); log.append("ERR " + k); sigs.append(sig()); continue
    push(k); log.append(f"{k} {got}"); sigs.append(sig())
    for b in truth(): fail(f"truth after {log[-1]}: {b}")
print("LOG", SEED, log, flush=True)
n = len(sigs)
for i in range(n - 2, -1, -1):
    bpy.ops.ed.undo(); d = diff(sigs[i], sig())
    if d: fail(f"undo of '{log[i+1]}' differs: {d[:8]}"); 
    for b in truth(): fail(f"truth after undo of {log[i+1]}: {b}")
for i in range(1, n):
    bpy.ops.ed.redo(); d = diff(sigs[i], sig())
    if d: fail(f"redo of '{log[i]}' differs: {d[:8]}")
f = os.path.join(tempfile.mkdtemp(), "p.blend"); bpy.ops.wm.save_as_mainfile(filepath=f)
d = diff(sigs[-1], sig())
if d: fail(f"after save: {d[:8]}")
bpy.ops.wm.open_mainfile(filepath=f); d = diff(sigs[-1], sig())
if d: fail(f"after open: {d[:8]}  {[(sigs[-1].get(k), sig().get(k)) for k in d[:3]]}")
for b in truth(): fail(f"truth after open: {b}")
print(f"DONE seed {SEED}: {n - 1} steps, {FAIL} differences, {time.time()-T0:.0f} s, file {os.path.getsize(f)//1024} kB", flush=True)
