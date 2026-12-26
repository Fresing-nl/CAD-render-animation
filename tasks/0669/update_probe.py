"""Task 0669: what one drag step and one played frame make Blender evaluate (the real app's window, stress project):
the IDs a depsgraph update lists by type, the objects that are not parts, and the frame step's time with the app's
handlers and drivers counted.

    BLENDER_USER_RESOURCES=~/fr_user xvfb-run -a blender <project.blend> --app-template fresing_render \
        --enable-event-simulate --python tasks/0669/update_probe.py -- <sheet> <out.txt>
"""
import collections, importlib, json, math, statistics, sys, time
import addon_utils, bpy

argv = sys.argv[sys.argv.index("--") + 1:]
P = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
m = lambda n: importlib.import_module(P + "." + n)  # noqa: E731
out = []
SEEN = []


def probe(scene, depsgraph):
    c = collections.Counter()
    other = collections.Counter()
    for u in depsgraph.updates:
        idd = u.id
        c[type(idd).__name__] += 1
        if isinstance(idd, bpy.types.Object) and idd.get("fr_kind") != "part":
            other[(idd.original.name if idd.original else idd.name)[:40] + f" [{idd.type}]"] += 1
    SEEN.append((c, other))


def main():
    sc = bpy.context.scene
    st, joints, animation = m("pccheck.stress"), m("blender.joints"), m("blender.animation")
    st.make_joints(sc, json.load(open(argv[0])))
    bpy.context.view_layer.update()
    name = st._joint(sc, ": Slew").name
    out.append(f"objects {len(bpy.data.objects)}, parts {sum(1 for o in sc.objects if o.get('fr_kind') == 'part')}, "
               f"meshes {len(bpy.data.meshes)}, materials {len(bpy.data.materials)}, node groups "
               f"{len(bpy.data.node_groups)}, images {len(bpy.data.images)}, actions {len(bpy.data.actions)}")
    drivers = sum(len(o.animation_data.drivers) for o in bpy.data.objects if o.animation_data)
    mods = collections.Counter(md.type for o in sc.objects for md in o.modifiers)
    cons = collections.Counter(c.type for o in sc.objects for c in o.constraints)
    out.append(f"object drivers {drivers}; modifiers {dict(mods)}; constraints {dict(cons)}")
    nonparts = collections.Counter(o.type for o in sc.objects if o.get("fr_kind") != "part")
    out.append(f"objects that are not parts: {dict(nonparts)}")
    bpy.app.handlers.depsgraph_update_post.append(probe)
    ts = []
    for k in range(10):
        SEEN.clear()
        t0 = time.perf_counter()
        joints.set_value(joints.find(sc, name), math.radians(3 * k + 3))
        bpy.context.view_layer.update()
        ts.append(time.perf_counter() - t0)
    c, other = SEEN[-1] if SEEN else ({}, {})
    out.append(f"\ndrag step median {statistics.median(ts) * 1000:.1f} ms; one update lists {dict(c)}")
    out.append("  objects in it that are not parts: " + ", ".join(f"{k} ×{v}" for k, v in other.most_common(25)))
    bpy.app.handlers.depsgraph_update_post.remove(probe)
    # a built animation, then frames
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "0669 probe", "25", 0.0
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.to_angle = "JOINT", name, 0.0, 3.0, math.radians(90)
    animation.bake(sc, a)
    ts = []
    for f in range(2, 42):
        t0 = time.perf_counter(); sc.frame_set(f); ts.append(time.perf_counter() - t0)
    out.append(f"\nbuilt (one joint step): frame_set median {statistics.median(ts) * 1000:.1f} ms")
    acts = collections.Counter()
    for o in bpy.data.objects:
        ad = o.animation_data
        if ad and ad.action:
            acts["object with an action"] += 1
    out.append(f"  {dict(acts)}; actions {len(bpy.data.actions)}; drivers now "
               f"{sum(len(o.animation_data.drivers) for o in bpy.data.objects if o.animation_data)}")
    bpy.app.handlers.depsgraph_update_post.append(probe)
    SEEN.clear()
    sc.frame_set(50)
    bpy.app.handlers.depsgraph_update_post.remove(probe)
    if SEEN:
        c, other = SEEN[-1]
        out.append(f"  one frame's update lists {dict(c)}")
        out.append("  objects in it that are not parts: " + ", ".join(f"{k} ×{v}" for k, v in other.most_common(25)))
    open(argv[1], "w").write("\n".join(out) + "\n")


def _t():
    try:
        w = bpy.context.window_manager.windows[0]
        w.event_simulate(type="ESC", value="PRESS", x=900, y=600)
        w.event_simulate(type="ESC", value="RELEASE", x=900, y=600)
        main()
    except Exception:  # noqa: BLE001
        import traceback
        out.append(traceback.format_exc())
        open(argv[1], "w").write("\n".join(out) + "\n")
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(_t, first_interval=6.0)
