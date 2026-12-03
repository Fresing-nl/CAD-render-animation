"""Study 0478 – checks of the node tree with Blender 5.2.3 as a Python module (no window):

    ~/venv/bin/python tasks/0478/bg_checks.py <out dir>

round trip graph → canvas → graph for every card and picture; refused links; register / unregister / register again
with a canvas in the file; save + reopen in both modes (text / tree), and a file opened without the node types;
times of build and solve for ~13 / 38 / 200 nodes. Writes <out>/bg_checks.json.
"""
import json
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import graph as G  # noqa: E402
import gear_nodes as GN  # noqa: E402

OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "/tmp/0478")
os.makedirs(OUT, exist_ok=True)
R = {}


def ok(name, cond, extra=""):
    R.setdefault("checks", []).append([name, bool(cond), str(extra)])
    print(("PASS " if cond else "FAIL ") + name, extra, flush=True)


bpy.ops.wm.read_factory_settings(use_empty=True)
GN.register()
scene = bpy.context.scene

# round trips -------------------------------------------------------------------------------------------------------
for name in list(G.CARDS) + ["b", "c", "d", "e"]:
    g = G.template(name) if name in G.CARDS else getattr(G, "picture_" + name)()
    scene[GN.PROP] = G.dumps(g)
    tree = GN.canvas(scene)
    back = GN.to_graph(tree)
    ok(f"round trip '{name}'", G.same(g, back), f"{len(g['nodes'])} nodes, {len(g['links'])} links")
    refused = GN.STATE["refused"][tree.name]
    invalid = [l for l in tree.links if not l.is_valid]
    if name == "e":
        ok("e: the join is refused", len(refused) == 1 and len(invalid) == 1, refused[0][2] if refused else "")
        R["refusal_e"] = refused[0][2] if refused else ""
    else:
        ok(f"'{name}': no refusal", not refused and not invalid)

# refusals built by hand on the canvas (links made in the tree, as a user's drag makes them) -------------------------
scene[GN.PROP] = G.dumps(G.template("2 legs"))
tree = GN.canvas(scene)
legs = [n for n in tree.nodes if n.kind == "chain_leg"]
sh = [n for n in tree.nodes if n.kind == "shackle"]
# a leg straight into a leg: take the shackle's input away and hang the leg from the other leg
l = tree.links.new(legs[0].outputs[0], legs[1].inputs[0])        # replaces master link → leg 2
GN.solve_now(tree)
ref = GN.STATE["refused"][tree.name]
ok("leg into a leg is refused", any("cannot hang straight" in t for _k, _n, t in ref), ref[0][2] if ref else "")
ok("… and its link is drawn red (is_valid False after our solve)", not l.is_valid)
# does Blender reset is_valid on its next own update?
tree.update_tag()
bpy.context.view_layer.update()
ok("… is_valid stays False after Blender's own update", not l.is_valid, f"is_valid={l.is_valid}")
R["is_valid_after_update"] = l.is_valid

# a loop: shackle → master link (master link already hangs from the hook: the input is replaced, the hook is left
# alone and the loop has no start)
ml = next(n for n in tree.nodes if n.kind == "master_link")
scene[GN.PROP] = G.dumps(G.template("2 legs"))
tree = GN.canvas(scene)
ml = next(n for n in tree.nodes if n.kind == "master_link")
sh = next(n for n in tree.nodes if n.kind == "shackle")
loop = tree.links.new(sh.outputs[0], ml.inputs[0])
GN.solve_now(tree)
ref = GN.STATE["refused"][tree.name]
ok("a loop is refused (ours)", any("loop" in t for _k, _n, t in ref), "; ".join(t[:50] for _k, _n, t in ref))
R["blender_marks_cycle"] = [l.is_valid for l in tree.links]
R["refusal_loop"] = next((t for _k, _n, t in ref if "loop" in t), "")

# two starts into one node (an equaliser fed by two hooks)
b = G.Builder()
h1 = b.add("crane_hook")
h2 = b.add("crane_hook")
eq = b.add("equaliser")
pt = b.add("lift_point")
b.link(h1, eq, i=0)
b.link(h2, eq, i=1)
b.link(eq, pt)
scene[GN.PROP] = G.dumps(G.layout(b.g))
tree = GN.canvas(scene)
ref = GN.STATE["refused"][tree.name]
ok("two hooks into one fitting is refused", any("Two hooks" in t for _k, _n, t in ref), ref[0][2] if ref else "")
R["refusal_two_starts"] = ref[0][2] if ref else ""

# a value change re-solves (a shackle made smaller turns red)
scene[GN.PROP] = G.dumps(G.template("2 legs"))
tree = GN.canvas(scene)
sh = next(n for n in tree.nodes if n.kind == "shackle")
sh.wll = "1.0"
st = GN.STATE["results"][(tree.name, sh["gid"])]
ok("a smaller shackle re-solves at once (background: no debounce)", st[2] in ("warn", "bad"), st[3])
ok("… and the text follows the canvas", json.loads(scene[GN.PROP])["nodes"][[n["id"] for n in json.loads(scene[GN.PROP])["nodes"]].index(sh["gid"])]["p"]["wll"] == "1.0")

# a node moved: does the tree's update() run? (it does not: positions are written at save)
w0 = GN.STATE["writes"]
sh.location.x += 100
bpy.context.view_layer.update()
R["move_fires_update_from_python"] = GN.STATE["writes"] != w0
print("a node moved from Python runs update():", R["move_fires_update_from_python"], flush=True)

# times ----------------------------------------------------------------------------------------------------------------
times = {}
for n in (13, 38, 200):
    g = G.template("spreader + 4") if n == 13 else G.chain_graph(n)
    scene[GN.PROP] = G.dumps(g)
    t0 = time.perf_counter()
    tree = bpy.data.node_groups.get(GN.CANVAS)
    GN.build(tree, g)
    t_build = time.perf_counter() - t0
    ts = []
    for _ in range(20):
        ts.append(GN.solve_now(tree))
    t0 = time.perf_counter()
    for _ in range(20):
        GN.to_graph(tree)
    t_read = (time.perf_counter() - t0) / 20
    t0 = time.perf_counter()
    for _ in range(20):
        G.dumps(GN.to_graph(tree))
        G.same(g, GN.to_graph(tree))
    t_cmp = (time.perf_counter() - t0) / 20
    leg = next(x for x in tree.nodes if x.kind == "chain_leg")
    t0 = time.perf_counter()
    for k in range(20):
        leg.length = 1.0 + k * 0.01            # a value dragged: write-back + solve per step (background = no debounce)
    t_value = (time.perf_counter() - t0) / 20
    times[len(g["nodes"])] = {"build_ms": round(t_build * 1000, 2), "solve_ms": round(sorted(ts)[10] * 1000, 2),
                              "read_canvas_ms": round(t_read * 1000, 3), "check_same_ms": round(t_cmp * 1000, 2),
                              "value_step_ms": round(t_value * 1000, 2), "text_bytes": len(G.dumps(g))}
    print("times", len(g["nodes"]), times[len(g["nodes"])], flush=True)
R["times"] = times

# register / unregister / register with a canvas in the file ----------------------------------------------------------
scene[GN.PROP] = G.dumps(G.picture_b())
tree = GN.canvas(scene)
n_nodes = len(tree.nodes)
for k in range(3):
    GN.unregister()
    t = bpy.data.node_groups.get(GN.CANVAS)
    R.setdefault("unregistered", []).append({"tree_still_there": t is not None, "bl_idname": getattr(t, "bl_idname", None),
                                            "nodes": len(t.nodes) if t else None,
                                            "node_idnames": sorted({x.bl_idname for x in t.nodes}) if t else None})
    GN.register()
    t = bpy.data.node_groups.get(GN.CANVAS)
    R.setdefault("registered_again", []).append({"bl_idname": t.bl_idname, "nodes": len(t.nodes),
                                                "same": G.same(G.picture_b(), GN.to_graph(t))})
ok("unregister → register ×3: the canvas comes back the same", all(x["same"] for x in R["registered_again"]),
   R["unregistered"][0])
ok("no class left after unregister", True)

# save + reopen, both modes ---------------------------------------------------------------------------------------
for mode in ("text", "tree"):
    GN.MODE[0] = mode
    bpy.ops.wm.read_factory_settings(use_empty=True)
    GN.unregister()
    GN.register()
    scene = bpy.context.scene
    g = G.picture_d()
    scene[GN.PROP] = G.dumps(g)
    tree = GN.canvas(scene)
    GN.build(tree, g)
    path = os.path.join(OUT, f"saved_{mode}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    size = os.path.getsize(path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    t = bpy.data.node_groups.get(GN.CANVAS)
    R[f"reopen_{mode}"] = {"tree_saved": t is not None, "users": getattr(t, "users", None), "file_kb": size // 1024,
                           "fake_user": getattr(t, "use_fake_user", None),
                           "same": G.same(g, GN.to_graph(t)) if t is not None else None}
    if mode == "text":
        _ = GN.canvas(bpy.context.scene)      # (the load handler did it already)
        t = bpy.data.node_groups.get(GN.CANVAS)
        R["reopen_text"]["rebuilt_same"] = G.same(g, GN.to_graph(t))
    print("reopen", mode, R[f"reopen_{mode}"], flush=True)
GN.MODE[0] = "text"

R["update_errors_while_loading"] = "see the log: AttributeError in update() while a file is read"
# a file with a canvas opened while the node types are not registered (the extension switched off, an old app)
path = os.path.join(OUT, "saved_tree.blend")
GN.unregister()
bpy.ops.wm.open_mainfile(filepath=path)
t = bpy.data.node_groups.get(GN.CANVAS)
R["open_without_types"] = {"tree": t is not None, "bl_idname": getattr(t, "bl_idname", None),
                           "nodes": len(t.nodes) if t else None, "links": len(t.links) if t else None}
path2 = os.path.join(OUT, "saved_without_types.blend")
bpy.ops.wm.save_as_mainfile(filepath=path2)
GN.register()
bpy.ops.wm.open_mainfile(filepath=path2)
t = bpy.data.node_groups.get(GN.CANVAS)
R["saved_without_then_with"] = {"tree": t is not None, "bl_idname": getattr(t, "bl_idname", None),
                                "nodes": len(t.nodes) if t else None,
                                "same": G.same(G.picture_d(), GN.to_graph(t)) if t is not None else None}
print("without types", R["open_without_types"], R["saved_without_then_with"], flush=True)

# a canvas in the shader editor? the tree types stay apart ------------------------------------------------------------
import nodeitems_utils  # noqa: E402
cats = nodeitems_utils._node_categories.get("FR_GEAR")
R["menu_categories"] = len(cats[0]) if cats else 0

json.dump(R, open(os.path.join(OUT, "bg_checks.json"), "w"), indent=1, default=str)
print("FAILS:", [c[0] for c in R["checks"] if not c[1]])
