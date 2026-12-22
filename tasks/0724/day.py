"""Task 0724: a mixed working day – ["day", seed, steps, save_every, path]: random but sensible steps through the app's own
buttons (``bpy.ops.fresing.…`` with an undo step, as a click) and values set as a slider does (value + undo step), with
real Ctrl+Z / Ctrl+Shift+Z keys. Every 20 steps: save, remember the project, open it again, compare. Every sixth step is
also undone and compared with the project before it, then redone and compared with after it. Lines in the step log:
    DAY <k> <action> <result> · DAYDIFF <k> <reopen|undo|redo|dangling> <what differs>"""

import os
import random
import time


def day(G, ci, seed, n, every, path):
    bpy, mod, mark = G["bpy"], G["mod"], G["mark"]
    rng = random.Random(seed)
    fast = os.environ.get("HUNT_DAY_CHECK", "6")
    diffs = [0]

    def sc():
        return bpy.context.scene

    def s():
        return sc().fresing

    def parts():
        return sorted((o.name for o in sc().objects if o.type == "MESH" and o.get("fr_name")))

    def pick(k=1):
        names = parts()
        bpy.ops.object.select_all(action="DESELECT")
        for nm in rng.sample(names, min(k, len(names))):
            o = sc().objects[nm]
            if o.visible_get():
                o.select_set(True)
                bpy.context.view_layer.objects.active = o

    def op(op_, how="EXEC_DEFAULT", **kw):
        return G["op_kw"]("fresing." + op_, how, kw)

    def push(msg):
        bpy.ops.ed.undo_push(message=msg)
        return msg

    def with_part(fn, k=1):
        def run():
            pick(k)
            push("Select")
            return fn()
        return run

    def idx(coll, index, group=None):
        c = getattr(s(), coll)
        if not len(c):
            return None
        setattr(s(), index, rng.randrange(len(c)))
        return c[getattr(s(), index)]

    def anim():
        a = s().animations
        return a[min(s().animations_index, len(a) - 1)] if len(a) else None

    def joint_value():
        j = idx("joints", "joints_index")
        if j is None:
            return "no joint"
        mod("blender.joints").set_value(j, rng.uniform(-0.3, 0.3))
        return push("Joint value")

    def rename(coll, index):
        def run():
            it = idx(coll, index)
            if it is None:
                return "none"
            it.name = f"{it.name[:18]} {rng.randrange(99)}"
            return push("Rename")
        return run

    def block_edit():
        a = anim()
        if a is None or not len(a.blocks):
            return "no step"
        a.blocks_index = rng.randrange(len(a.blocks))
        b = a.blocks[a.blocks_index]
        b.duration = round(rng.uniform(0.2, 1.5), 2)
        return push("Step length")

    def block_add():
        kinds = [k.id for k in mod("blender.steps").all()]
        return op("block_add", kind=rng.choice(kinds))

    def build():
        a = anim()
        if a is None:
            return "none"
        for b in a.blocks:                      # keep the day short: no step beyond 6 s
            if b.start_rule != "AFTER" and b.start > 6:
                b.start = 1.0
            if b.duration > 2:
                b.duration = 1.0
        return op("anim_build")

    def words():
        s().looks_words = rng.choice(["frames RAL 5010, bolts zinc", "hull red, deck RAL 6011, pipes chrome"]) \
            if hasattr(s(), "looks_words") else ""
        return op("looks_words_apply")

    def update():
        r = next((o for o in sc().objects if o.get("fr_cache") and not o.parent), None)
        if r is None or not os.path.isdir(str(r["fr_cache"])):
            return "no model / cache"
        a = (len(parts()), len(s().joints))
        mod("blender.reimport").update_model(bpy.context, r, str(r["fr_cache"]))
        push("Update")
        b = (len(parts()), len(s().joints))
        if a != b:
            mark("DAYDIFF", ci, "-", "update", f"parts, joints {a} -> {b}")
        return f"{a} -> {b}"

    def frame():
        sc().frame_set(rng.randrange(1, max(2, min(sc().frame_end, 120))))
        return "frame"

    def move():
        pick()
        o = bpy.context.view_layer.objects.active
        return op("place_step", index=rng.randrange(3), sign=rng.choice((1, -1))) if o else "none"

    ACTIONS = [
        (6, "joint add", with_part(lambda: op("joint_add", axis=rng.choice("XYZ"), kind=rng.choice(("ROTATE", "SLIDE"))))),
        (10, "joint value", joint_value), (3, "joint rename", rename("joints", "joints_index")),
        (2, "joint flip", lambda: (idx("joints", "joints_index"), op("joint_flip"))[1]),
        (2, "joint remove", lambda: (idx("joints", "joints_index"), op("joint_remove"))[1]),
        (4, "pose save", lambda: op("pose_save", name=f"Pose {rng.randrange(99)}")),
        (3, "pose apply", lambda: (idx("poses", "poses_index"), op("pose_apply"))[1]),
        (3, "pose reset", lambda: op("pose_reset")),
        (3, "visibility save", lambda: op("vis_save", name=f"Vis {rng.randrange(99)}")),
        (3, "scene save", lambda: op("shot_save", name=f"Shot {rng.randrange(99)}")),
        (3, "scene apply", lambda: (idx("shots", "shots_index"), op("shot_apply"))[1]),
        (8, "step add", block_add), (5, "step edit", block_edit), # "step duplicate" left out: it stops the app by itself (repro/duplicate_step.json)
       
        (2, "step move", lambda: op("block_move", direction=rng.choice(("UP", "DOWN")))),
        (2, "step remove", lambda: op("block_remove")), (1, "animation add", lambda: op("anim_add")),
        (4, "build", build), (3, "stop", lambda: op("anim_clear")), (4, "frame", frame),
        (4, "group add", lambda: op("group_add", name=f"Group {rng.randrange(99)}")),
        (6, "group assign", with_part(lambda: (idx("groups", "groups_index"), op("group_assign"))[1], 5)),
        (2, "group remove", lambda: (idx("groups", "groups_index"), op("group_remove"))[1]),
        (3, "looks from words", words), (2, "colours save", lambda: op("scheme_save", name=f"Col {rng.randrange(99)}")),
        (2, "rules", lambda: op("apply_rules")),
        (5, "hide", with_part(lambda: op("hide_selected"), 6)), (3, "show all", lambda: op("show_all")),
        (3, "exclude", with_part(lambda: op("exclude_selected"), 2)), (2, "bring back", lambda: op("restore_excluded")),
        (3, "x-ray", with_part(lambda: op("xray_selected"), 2)), (2, "x-ray off", lambda: op("xray_clear_all")),
        (3, "remove part", with_part(lambda: op("remove"))), (2, "put back", lambda: op("place_back")),
        (4, "move part", move), (2, "copy, paste", with_part(lambda: op("copy") + op("paste", open_place=False))),
        (3, "camera add", lambda: op("camera_add")), (2, "camera remove", lambda: op("camera_remove")),
        (2, "propose shots", lambda: op("propose_shots")), (2, "more shots", lambda: op("propose_shots", others=True)),
        (2, "shot light", lambda: op("shot_light")), (2, "turntable", lambda: op("turntable", checked=True)),
        (4, "label", with_part(lambda: op("callout_add", part=bpy.context.view_layer.objects.active.name,
                                          text=f"Label {rng.randrange(99)}"))),
        (1, "label remove", lambda: op("callout_remove")),
        (3, "light look", lambda: op("light_look", look=rng.choice(list(mod("core.studio").LOOKS)))),
        (2, "weather", lambda: op("weather_preset")), (2, "prop", lambda: op("prop_add", kind="PERSON")),
        (2, "cut", with_part(lambda: op("cut_add"))), (1, "cut remove", lambda: op("cut_remove")),
        (3, "lead new", lambda: op("lead_new")), (4, "lead row", lambda: op("lead_row_add")),
        (3, "lead child", lambda: op("lead_add_child")), (2, "lead rename", rename("lead_motions", "lead_index")),
        (2, "lead remove", lambda: op("lead_remove")), (2, "exploded view", lambda: op("xv_new")),
        (2, "exploded remove", lambda: op("xv_remove")), (2, "update model", update),
        (2, "client view", lambda: op("workspace_pick", name="Client view") + op("workspace_pick", name="All functions")),
        (3, "queue", lambda: op("queue_add", kind="STILL", when="LATER", checked=True)),
        (3, "window", lambda: op(rng.choice(["settings", "screens_window", "gear_window", "materials", "multi_window",
                                             "maker", "xv_window", "parts_list", "lead_edit", "search"]),
                                 "INVOKE_DEFAULT")),
    ]
    pool = [(nm, fn) for w, nm, fn in ACTIONS for _ in range(w)]

    def diff(k, what, a, b):
        rows = G["differ"](a, b)
        if rows:
            diffs[0] += 1
            mark("DAYDIFF", ci, k, what, len(rows), " | ".join(r[:200] for r in rows[:10]))

    def dangling(k):
        d = G["diag"]()
        if not d.startswith("0 bad"):
            diffs[0] += 1
            mark("DAYDIFF", ci, k, "dangling", d[:700])

    def act(nm, fn):
        with G["override"]():
            try:
                return str(fn())
            except Exception as exc:  # noqa: BLE001
                import traceback
                print(traceback.format_exc(), flush=True)
                return f"EXC {type(exc).__name__}: {str(exc)[:200]}"

    t0 = time.time()
    done = []
    for k in range(n):
        if bpy.context.scene.fresing.ws_name == "Client view":       # an undo put the project back in it: out again
            mark("DAY", ci, k, "back in the Client view: left it", act("", lambda: op("workspace_pick", name="All functions")))
            yield 0.6
        r = rng.random()
        if r < 0.13:
            mark("DAY", ci, k, "Ctrl+Z")
            for _ in range(rng.choice((1, 1, 2, 3))):
                G["key"]("Z", ctrl=True)
                yield 0.3
            dangling(k)
        elif r < 0.19:
            mark("DAY", ci, k, "Ctrl+Shift+Z")
            G["key"]("Z", ctrl=True, shift=True)
            yield 0.4
            dangling(k)
        elif r < 0.22:
            mark("DAY", ci, k, "Esc")
            G["key"]("ESC", everywhere=True)
            yield 0.3
        elif r < 0.25:
            mark("DAY", ci, k, "close windows")
            yield from G["extra"]("closewins", [], None, ci)
        else:
            nm, fn = rng.choice(pool)
            if int(fast) and k % int(fast) == 0:
                bpy.ops.ed.undo_push(message="Before")
                A = G["summary"]()
                mark("DAY", ci, k, nm + " (undone, redone)")
                res = act(nm, fn)
                yield 0.4
                B = G["summary"]()
                mark("DAYRES", ci, k, res)
                # the steps in between are not known: undo until the project is as before, at most 6
                if "FINISHED" in res or res in ("Joint value", "Rename", "Step length"):
                    best = None
                    for u in range(1, 7):
                        G["key"]("Z", ctrl=True)
                        yield 0.4
                        rows = G["differ"](A, G["summary"]())
                        best = rows if best is None or len(rows) < len(best) else best
                        if not rows:
                            break
                    if best:
                        diffs[0] += 1
                        mark("DAYDIFF", ci, k, "undo", nm, len(best), " | ".join(x[:200] for x in best[:8]))
                    for _ in range(u):
                        G["key"]("Z", ctrl=True, shift=True)
                        yield 0.4
                    if not best:
                        rows = G["differ"](B, G["summary"]())
                        if rows:
                            diffs[0] += 1
                            mark("DAYDIFF", ci, k, "redo", nm, len(rows), " | ".join(x[:200] for x in rows[:8]))
                    dangling(k)
            else:
                mark("DAY", ci, k, nm)
                res = act(nm, fn)
                mark("DAYRES", ci, k, res)
                yield 0.4
            done.append(nm)
        if (k + 1) % every == 0:
            G["key"]("ESC", everywhere=True)
            yield 0.5
            t = time.time()
            A = G["summary"]()
            with G["override"]():
                bpy.ops.wm.save_as_mainfile(filepath=path, check_existing=False)
            diff(k, "save", A, G["summary"]())
            yield 0.3
            with G["override"]():
                bpy.ops.wm.open_mainfile(filepath=path, load_ui=True)
            yield 3.0
            diff(k, "reopen", A, G["summary"]())
            if sc().get("fr_xv_at_save") is not None:            # an exploded view was shown when it was saved
                X = mod("blender.xviews")
                at = dict(sc()["fr_xv_at_save"])
                see = lambda: (at, X.STATS.get("load"), len(X._S["touched"]), X._S.get("view"),  # noqa: E731
                               [v.name for v in s().exploded_views], str(X.active_view(sc()) and X.active_view(sc()).name))
                mark("DAYXV", ci, k, str(see()))
                yield 8.0
                mark("DAYXV", ci, k, str(see()), len(G["differ"](A, G["summary"]())))
            dangling(k)
            mark("DAYSAVE", ci, k, f"{time.time() - t:.0f} s, {A['counts']}")
    return f"{n} steps, {diffs[0]} differences, {time.time() - t0:.0f} s"
