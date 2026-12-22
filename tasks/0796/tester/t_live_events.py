"""What the user can do to the scene while the water lives (background Blender, NumPy solver). python t_live_events.py <case>"""
from t_live_util import *
case = sys.argv[1]
def water_reacts(W): return f"patch bed raised {float(W.p.T.sum())*W.p.dx**2*1e3:.0f} l"
def rock(): return scenes.rock(0.1)
def start_changed():
    sc, W, i = scenes.wheels(0.15); sc.frame_set(20); a = full(); sc.frame_start = 15; sc.frame_set(16); sc.frame_set(20)
    print("start 1 -> 15, no other event: solver still starts at", W.start, "| frame 20 same as before:", differ(a, full()) or "same"); sc.frame_start = -10; sc.frame_set(-5); x = full(); sc.frame_set(-9); print("start -10: frames -5 and -9 alike:", not differ(x, full()), "W.start", W.start)
def end_longer():
    sc, W, i = scenes.wheels(0.15); sc.frame_end = 40; W.read_path(sc); sc.frame_set(40); sc.frame_end = 80
    sc.frame_set(80); jump = full(); k = [f for f in range(41, 81) if f not in W.path]; print("frames without a path:", len(k))
    sc.frame_set(60); j60 = full(); W.drop(41); W.path = {f: m for f, m in W.path.items() if f <= 40}
    for f in range(41, 81): sc.frame_set(f)
    print("end 40 -> 80: jump to 80 against played to 80:", differ(jump, full()) or "same", f"{np.abs(np.frombuffer(jump[0],'f')-Zs()).max()*1e3:.0f} mm"); sc.frame_set(60); print("  frame 60:", differ(j60, full()) or "same", f"{np.abs(np.frombuffer(j60[0],'f')-Zs()).max()*1e3:.0f} mm")
def end_shorter():
    sc, W, i = scenes.wheels(0.15); sc.frame_set(50); a = full(); sc.frame_end = 30; W.read_path(sc); sc.frame_set(50); print("end 30, at frame 50 the water shows frame 30, the wheels frame 50; same as before:", differ(a, full()) or "same", "last seen", max(W.seen))
def deleted():
    sc, W, i = rock(); a = Zs(); bpy.data.objects.remove(bpy.data.objects["Rock"]); bpy.context.view_layer.update(); print("deleted: mode", W.mode, "(time = nothing noticed)"); sc.frame_set(2); print(" next frame: changed", np.abs(Zs() - a).max() > .01, water_reacts(W)); sc.frame_set(1); print(" ok, both gone:", [bpy.data.objects.remove(bpy.data.objects["Rock 2"])], sc.frame_set(3), water_reacts(W))
def renamed():
    sc, W, i = rock(); print(water_reacts(W)); bpy.data.objects["Rock"].name = "Big stone"; sc.frame_set(2); sc.frame_set(3); print("renamed:", water_reacts(W), "(the rock is still there)")
    e = bpy.data.objects.new("Rock", None); sc.collection.objects.link(e); e.location = (0, 24, 0); bpy.context.view_layer.update(); sc.frame_set(5); print(" an empty called Rock now stands for it:", water_reacts(W))
def hidden():
    sc, W, i = rock()
    for how in ("hide_viewport", "hide_render", "hide_set"):
        ob = bpy.data.objects["Rock"]; (ob.hide_set(True) if how == "hide_set" else setattr(ob, how, True)); bpy.context.view_layer.update(); sc.frame_set(sc.frame_current + 1); print(how, water_reacts(W)); (ob.hide_set(False) if how == "hide_set" else setattr(ob, how, False))
def parented():
    sc, W, i = rock(); ob = bpy.data.objects["Rock"]; e = bpy.data.objects.new("Tow", None); sc.collection.objects.link(e); ob.parent = e
    for f, x in ((1, 0), (40, 3)): e.location.x = x; e.keyframe_insert("location", frame=f)
    sc.frame_set(1); r = W.read_path(sc); print("parent keyed: first changed", r, "moves", round(float(W.path[40][0][0, 3] - W.path[1][0][0, 3]), 2)); sc.frame_set(20); a = full(); sc.frame_set(3); sc.frame_set(20); print(" again:", differ(a, full()) or "same")
    ob.parent = None; e.animation_data_clear()
def nla():
    sc, W, i = rock(); ob = bpy.data.objects["Rock"]; x0 = ob.location.x
    for f, x in ((1, 0), (40, 3)): ob.location.x = x0 + x; ob.keyframe_insert("location", frame=f)
    ac = ob.animation_data.action; tr = ob.animation_data.nla_tracks.new(); tr.strips.new("a", 1, ac); ob.animation_data.action = None; sc.frame_set(1); W.read_path(sc)
    print("moved by an NLA strip: path length", round(float(W.path[40][0][0, 3] - W.path[1][0][0, 3]), 2), "m (true 3)"); sc.frame_set(30); a = full(); sc.frame_set(1)
    for f in range(1, 31): sc.frame_set(f)
    print(" jump to 30 against play to 30:", differ(a, full()) or "same", f"{np.abs(np.frombuffer(a[0],'f')-Zs()).max()*1e3:.0f} mm")
def lattice():
    sc, W, i = rock(); ob = bpy.data.objects["Rock"]; a = float(W.p.T.sum()); m = ob.modifiers.new("A", "ARRAY"); m.count = 3; m.relative_offset_displace = (0, 1.2, 0); bpy.context.view_layer.update(); W.drop(-999); sc.frame_set(2); print("Array modifier x3: bed", a, float(W.p.T.sum()), "(modifiers are not read)")
def unkeyed():
    sc, W, i = scenes.wheels(0.15); sc.frame_set(10); ob = bpy.data.objects["Wheel 1"]; o2 = bpy.data.objects["Body"]
    ob.location.x += .7; o2.location.z += 1; bpy.context.view_layer.update(); a, b = ob.location.x, o2.location.z; print("moved by hand, not keyed; mode", W.mode); live._reread(); print("after live.py read the path by itself (calm / any key changed): wheel moved back", round(a - ob.location.x, 2), "m, another part (not in the water list) moved back", round(b - o2.location.z, 2), "m")
def subframe():
    sc, W, i = scenes.wheels(0.15)
    for f in range(1, 40): sc.frame_set(f)
    n = len(W.seen); a = W.seen[39]["z"].copy(); sc.frame_set(20, subframe=.5); print("kept pictures", n, "-> after one half frame", len(W.seen)); sc.frame_set(39); print("frame 39 afterwards:", "same" if np.array_equal(a, W.seen[39]["z"]) else f"different, {np.abs(a-W.seen[39]['z']).max()*1e3:.0f} mm")
def twice():
    sc, W, i = rock(); x, y = i["at"]; print("added a second time …"); W2 = live.add(sc, "river 1", [(bpy.data.objects["Rock"], 0)], (x - 2, y - 3, x + 5, y + 3), .1); print("objects", [o.name for o in bpy.data.objects if "moving" in o.name]); sc.frame_set(2)
def removed():
    sc, W, i = rock(); r = bpy.data.objects[W.river].data; n = len(r.polygons); live.remove(); print("after remove(): river faces still cut", len(r.polygons) == n, "moving water objects left", [o.name for o in bpy.data.objects if "moving" in o.name])
def off_patch():
    sc, W, i = rock(); ob = bpy.data.objects["Rock"]; ob.location.x += 500; bpy.context.view_layer.update(); sc.frame_set(2); sc.frame_set(1); print("outside the patch:", water_reacts(W), "still ok")
    ob.scale = (0, 0, 0); bpy.context.view_layer.update(); sc.frame_set(3); print("scale 0 ok")
def zero_scale():
    sc, W, i = scenes.rock(0.1, live=False); ob = bpy.data.objects["Rock"]; ob.scale = (0, 0, 0); bpy.context.view_layer.update(); W = live.add(sc, "river 1", [(ob, 0)], (-3, 19, 5, 25), .1); ob.scale = (1, 1, 1); bpy.context.view_layer.update(); sc.frame_set(2); print("added at scale 0 then 1:", water_reacts(W))
def scaled_up():
    sc, W, i = scenes.rock(0.1); ob = bpy.data.objects["Rock"]; ob.scale = (6, 6, 6); bpy.context.view_layer.update(); sc.frame_set(2); T = W.p.Tw > 0; g = T[:, 1:-1] ; hol = (~T[1:-1, 1:-1] & T[1:-1, :-2] & T[1:-1, 2:] & T[:-2, 1:-1] & T[2:, 1:-1]).sum(); print("scaled 6x after adding: cells covered", int(T.sum()), "single-cell holes in it", int(hol))
def flatmesh():
    sc, W, i = scenes.rock(0.1, live=False)
    for nm, V, E, T in (("points only", [(0, 0, 0), (1, 0, 0)], [], []), ("empty mesh", [], [], []), ("one flat face", [(0, 0, 0), (1, 0, 0), (1, 1, 0)], [], [(0, 1, 2)]), ("zero-area", [(0, 0, 0)] * 3, [], [(0, 1, 2)])):
        me = bpy.data.meshes.new(nm); me.from_pydata(V, E, T); o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); o.location = (0, 22, i["level"] - .1); bpy.context.view_layer.update()
        run(nm, lambda: water_reacts(live.add(sc, "river 1", [(o, 0)], (-3, 19, 5, 25), .1)))
        for q in [q for q in bpy.data.objects if "moving" in q.name]: bpy.data.objects.remove(q)
    c = bpy.data.objects.new("curve", bpy.data.curves.new("c", "CURVE")); sc.collection.objects.link(c); run("curve object", lambda: water_reacts(live.add(sc, "river 1", [(c, 0)], (-3, 19, 5, 25), .1)))
    c = bpy.data.objects.new("e", None); sc.collection.objects.link(c); run("empty object", lambda: water_reacts(live.add(sc, "river 1", [(c, 0)], (-3, 19, 5, 25), .1)))
def big():
    import resource
    for s in (10, 20, 40):
        n = shapes.of_mesh; V = np.array([(x, y, z) for x in (0, s) for y in (0, s) for z in (0, 3)], float); Tq = [(0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]; t = time.time(); P = n(V, Tq, .05 * .45); t1 = time.time() - t
        p = flat(100, 100, .05, .6, closed=True); b = FP.Body(P); t = time.time(); p.frame([(b, M(0, 0, 0), (0, 0))]); print(f"part {s} x {s} m at 5 cm cells: {len(P)/1e6:.1f} M points, made in {t1:.1f} s, one frame {time.time()-t:.2f} s, peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6:.1f} GB", flush=True)
t = time.time()
try: globals()[case]()
except Exception: print("CRASH", traceback.format_exc()[-700:])
print(f"[{case} {time.time()-t:.0f}s]", flush=True)
