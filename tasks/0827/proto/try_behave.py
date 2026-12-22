"""Is a library part a real part? Each question tried in the app (Blender as a module), one JSON line per answer.
~/venv/bin/python tasks/0827/proto/try_behave.py <out dir> <group: machine | gears | out>"""
import json, math, os, sys, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [ROOT, HERE]
import bpy, addon_utils
from mathutils import Matrix, Vector
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles", default_set=True)
import fresing_render
fresing_render.register()
from fresing_render.blender import animation, build, clash, copy, joints, logic, reimport, tour, web3d, workspaces
import lib
out, group = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
DATA, RES = os.path.join(ROOT, "tests", "data"), {}
def upd(): bpy.context.view_layer.update(); bpy.context.view_layer.update()
def say(k, v): RES[k] = v; print(k, "=>", v, flush=True)
def tried(f):
    try: f()
    except Exception as e: say(f.__name__, "FAILED " + repr(e)); traceback.print_exc()
def ob(sc, name): return next(o for o in sc.objects if o.get("fr_name") == name)

def machine():
    bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_a.step"), quality="draft")
    sc = bpy.context.scene; workspaces.use_all(sc); tour._boom_joint(sc); upd()
    boom = next(o for o in ob(sc, "BOOM.ASM").children_recursive if o.type == "MESH" and max(o.dimensions) > 0.5)
    at = boom.matrix_world @ Matrix.Translation(Vector(boom.bound_box[6]))
    s, _n = lib.KINDS["wheel"].read("400 x 100", lib.KINDS["wheel"].start)
    r = lib.make(sc, "wheel", s, at=at, on=boom, joints=True); upd()
    rel = lambda: boom.matrix_world.inverted() @ r.matrix_world
    a = rel(); j = joints.find(sc, "Boom"); joints.set_value(j, math.radians(30)); upd(); b = rel()
    say("rides on a moving part (mm off)", round(max(abs(a[i][3] - b[i][3]) for i in range(3)) * 1000, 4))
    w = next(x for x in sc.fresing.joints if "turn" in x.name); tyre = lib.objects(r)["Wheel/Tyre"]
    c0 = tyre.matrix_world.copy(); joints.set_value(w, math.radians(90)); upd()
    d = c0.inverted() @ tyre.matrix_world
    say("turns about its axle while it rides (deg, mm off)", (round(math.degrees(d.to_quaternion().angle), 3), round(d.translation.length * 1000, 4)))
    c = lib.objects(r)["Wheel/Centre"]; me = c.data; k = me["fr_axis_faces"]
    small = min(range(0, len(k), 3), key=lambda i: abs(me["fr_axis_radii"][i // 3] - s["bore"] / 2))
    say("click in its own hole gives", joints.axis_from_hit(c, k[small], c.matrix_world.translation, Vector((0, 0, 1)))[2])
    logic.set_hidden_many(sc, [r], True) if False else None
    names = [o.name for o in lib.objects(r).values()]
    lib.change(sc, r, lib.KINDS["wheel"].read("600 x 150", s)[0]); upd()
    say("resized in place: same objects, joint value kept", (names == [o.name for o in lib.objects(r).values()], round(math.degrees(joints.get_value(next(x for x in sc.fresing.joints if "turn" in x.name))), 2)))
    joints.set_value(joints.find(sc, "Boom"), 0.0); upd()
    n = len(sc.fresing.joints); cd = os.path.join(out, "cache_b")
    from fresing_render.importer import runner
    job = runner.ImportJob(os.path.join(DATA, "test_crane_b.step"), "draft", out + "/cache"); job.start()
    while not job.done: job.poll(); time.sleep(.05)
    before = r.matrix_world.copy(); tgt = r.constraints[0].target.name
    rep = reimport.update_model(bpy.context, ob(sc, "TEST.CRANE") if any(o.get("fr_name") == "TEST.CRANE" for o in sc.objects) else build.model_roots(sc)[0], job.cache_dir); upd()
    con = r.constraints[0]
    say("after a model update: joints kept", (n, len(sc.fresing.joints)))
    say("... its hold on the machine's part", (con.target is not None and con.target.name in sc.objects, "same object" if con.target and con.target.name == tgt else str(con.target)))
    bo = joints.find(sc, "Boom"); a = r.matrix_world.copy(); joints.set_value(bo, math.radians(20)); upd()
    say("... and it still rides", (r.matrix_world.translation - a.translation).length > 0.01)

def copies():
    sc = bpy.context.scene; workspaces.use_all(sc)
    r = lib.make(sc, "wheel", joints=True); upd()
    res = copy.paste(sc, [r]); upd()
    rs = [o for o in bpy.data.objects if lib.TAG in o]
    say("Ctrl+C, Ctrl+V: parts, joints", (len(rs), len(sc.fresing.joints)))
    if len(rs) > 1:
        r2 = next(o for o in rs if o is not r); m1, m2 = [next(o for o in lib.objects(x).values() if o.name.startswith("Tyre")).data for x in (r, r2)]
        say("... the copy shares the mesh with the first", m1 is m2)
        s = lib.data(r2)["s"]; n0 = len(m1.vertices); lib.change(sc, r2, lib.KINDS["wheel"].read("300 x 80", s)[0]); upd()
        d = [max(o.dimensions) for o in (lib.objects(r)["Wheel/Tyre"], next(o for o in lib.objects(r2).values() if o.name.startswith("Tyre")))]
        say("... the copy made 300: first and copy measure (mm)", [round(x * 1000) for x in d])
        say("... own collection (found by root_of)", lib.root_of(lib.objects(r2)["Wheel/Tyre"]) is r2)

def gears():
    sc = bpy.context.scene; workspaces.use_all(sc)
    worst = {}
    for text in ("m4 24:48", "m2 17:60", "m10 12:35"):
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        while len(sc.fresing.joints): sc.fresing.joints.remove(0)
        s = lib.KINDS["gears"].read(text, lib.KINDS["gears"].start)[0]
        s["w"] = 0.02
        r = lib.make(sc, "gears", s, joints=True); upd()
        g1, g2 = [next(x for x in sc.fresing.joints if x.name.endswith(f"gear {i}")) for i in (1, 2)]
        joints.set_value(g1, math.radians(36)); upd()
        m = [lib.objects(r)[f"Gear {i}/Gear"].matrix_world.to_euler().z for i in (1, 2)]
        say(f"{text}: gear 1 turned 36, gear 2 turned (deg; should be {-36 * s['z1'] / s['z2']:.3f})", round(math.degrees(m[1]), 4))
        # outlines at 40 steps of one tooth: the deepest a corner of one lies in the other (mm), by polygons
        import numpy as np, shapes, kinds
        A, B = [shapes._loop(kinds.tooth_outline(s["m"], z, steps=25)) for z in (s["z1"], s["z2"])]
        a = kinds.Gears.centre2(s); deep, gap = 0.0, 9.0
        near = lambda P, c, R: P[np.linalg.norm(P - c, axis=1) < R]
        for k in range(40):
            t = 2 * math.pi / s["z1"] * k / 40; t2 = -t * s["z1"] / s["z2"] + math.pi + math.pi / s["z2"]
            P = A @ np.array(((math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))))
            Q = B @ np.array(((math.cos(t2), math.sin(t2)), (-math.sin(t2), math.cos(t2)))) + (a, 0)
            for X, Y in ((P, Q), (Q, P)):
                X = X[np.linalg.norm(X - (s["m"] * s["z1"] / 2, 0), axis=1) < 3.5 * s["m"]]
                y0, y1 = Y, np.roll(Y, -1, 0); e = y1 - y0
                h = X[:, None] - y0[None]; u = np.clip((h * e).sum(2) / np.maximum((e * e).sum(1), 1e-30), 0, 1)
                D = np.linalg.norm(h - u[..., None] * e, axis=2).min(1)
                up = (y0[:, 1] <= X[:, None, 1]) != (y1[:, 1] <= X[:, None, 1])
                xs = y0[:, 0] + (X[:, None, 1] - y0[:, 1]) / np.where(e[:, 1] == 0, 1e-30, e[:, 1]) * e[:, 0]
                inside = ((up & (xs > X[:, None, 0])).sum(1) % 2) == 1
                if inside.any(): deep = max(deep, float(D[inside].max()))
                gap = min(gap, float(D[~inside].min()))
        say(f"{text}: over one tooth: deepest overlap, smallest gap (mm)", (round(deep * 1000, 4), round(gap * 1000, 4)))
    a = sc.fresing.animations.add(); a.name, a.fps = "Turn", "25"
    lm_ok = False
    from fresing_render.blender import lead_motions
    g1 = next(x for x in sc.fresing.joints if x.name.endswith("gear 1"))
    lm = lead_motions.add(sc, "Drive", [dict(joint=g1.name, at0=0.0, at1=math.radians(60))], seconds=2.0) if False else None
    b = a.blocks.add() if hasattr(a, "blocks") else None
    if b is not None:
        b.kind = "JOINT"; b.joint = g1.name if hasattr(b, "joint") else ""
    say("anim block fields", [p.identifier for p in b.bl_rna.properties if "joint" in p.identifier or "value" in p.identifier or "target" in p.identifier][:12] if b is not None else None)

def outs():
    sc = bpy.context.scene; workspaces.use_all(sc)
    texts = {"wheel": "400 x 100", "truck": "315/80 R22.5", "pipe": "DN 200", "rail": "1100", "gears": "m4 24:48"}
    empty = os.path.join(out, "empty.blend"); bpy.ops.wm.save_as_mainfile(filepath=empty, compress=True); base = os.path.getsize(empty)
    for i, (n, text) in enumerate(texts.items()):
        k = "wheel" if n == "truck" else n
        r = lib.make(sc, k, lib.KINDS[k].read(text, lib.KINDS[k].start)[0], at=Matrix.Translation((i * 3.0, 0, 0))); upd()
        f = os.path.join(out, "one.blend"); bpy.ops.wm.save_as_mainfile(filepath=f, compress=True); z = os.path.getsize(f)
        t = time.perf_counter(); p = os.path.join(out, n + ".step"); cnt = lib.to_step(r, p); dt = time.perf_counter() - t
        say(n, dict(numbers_bytes=len(r[lib.TAG]), project_kb=round((z - base) / 1000), step_s=round(dt, 2), step_kb=round(os.path.getsize(p) / 1000), solids=cnt)); base = z
    t = time.perf_counter(); g = web3d.export(sc, os.path.join(out, "all.glb"), size=512, page=False, light="LIVE")
    say("3D page model of all five", (round(time.perf_counter() - t, 1), "s", round(os.path.getsize(os.path.join(out, "all.glb")) / 1000), "kB"))
    # the project in a plain Blender without the app
    import subprocess
    code = "import bpy,sys;bpy.ops.wm.open_mainfile(filepath=sys.argv[1]);print('PLAIN',sum(1 for o in bpy.data.objects if o.type=='MESH' and len(o.data.polygons)))"
    say("opened without the app: parts with a shape", subprocess.run([sys.executable, "-c", code, os.path.join(out, "one.blend")], capture_output=True, text=True).stdout.split("PLAIN")[-1].strip())
    for n in texts:
        from fresing_render.importer import runner
        job = runner.ImportJob(os.path.join(out, n + ".step"), "normal", out + "/cache"); job.start()
        while not job.done: job.poll(); time.sleep(.02)
        if job.error: say(n + " read back", job.error); continue
        rr = build.build(job.cache_dir); upd()
        def box(objs):
            P = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" for c in o.bound_box]
            return [max(p[i] for p in P) - min(p[i] for p in P) for i in range(3)]
        mine = next(o for o in bpy.data.objects if lib.TAG in o and abs(o.location.x - 3.0 * list(texts).index(n)) < 1e-6)
        A, B = box(lib.objects(mine).values()), box(rr.children_recursive)
        say(n + ": read back from STEP, biggest difference in size (mm)", round(max(abs(a - b) for a, b in zip(A, B)) * 1000, 2))

for f in {"machine": (machine,), "gears": (gears,), "copies": (copies,), "out": (outs,)}[group]: tried(f)
json.dump(RES, open(os.path.join(out, group + ".json"), "w"), indent=1, default=str)
