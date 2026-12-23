"""0829a: sling tables in the app (bpy module). Run: ~/venv/bin/python t2_tables_app.py"""
import json, os, sys, tempfile, time
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R, R + "/tests"]
os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
W = tempfile.mkdtemp()
import bpy, fresing_render
from fresing_render.blender import locations
from fresing_render.core import locations as L, sling_standard as SS, lifting_library as LL, lifting_set as LS
os.environ[locations.ENV] = os.path.join(W, "config", L.STATE_FILE)
fresing_render.register()
from fresing_render.blender import prefs, ops_sling_tables as O, sling_tables as ST, lifting as BL, gear_nodes as GN
if prefs.get() is None:
    e = bpy.context.preferences.addons.new(); e.module = prefs.ADDON_ID
import test_sling_tables as T, test_sling_tables_window as TW
locations.forget(); locations.set_mine_root(W + "/Library")
sub = next(k.sub for k in L.KINDS if k.key == "lifting"); os.makedirs(f"{W}/Library/{sub}"); locations.look_again()
lib = f"{W}/Library/{sub}"

print("== 1 a new table saved over another one (and over own gear) of the same name")
own = LL.new_item("spreader", "", "Yoke 12", wll=12.0, mass=0.4); LL.write_item(own, lib)
print("own gear before:", [(i.data["name"], i.kind) for i in LL.list_items(lib, None)])
O.start(None); O.draft().std.name = "Yoke 12"; TW._op("sling_table_save"); print("message:", O._S["message"][:60])
print("after:", [(i.data["name"], i.kind) for i in LL.list_items(lib, None)])
TW._op("sling_table_new"); O.draft().set_field("label", "first"); TW._op("sling_table_save")
TW._op("sling_table_new"); O.draft().set_field("label", "second"); TW._op("sling_table_save"); print("message:", O._S["message"][:60])
print("tables 'My slings':", [t.rows["round_sling"][0].label for t in ST.tables() if t.name == "My slings"])

print("== 2 unsaved changes when another table is opened / started")
O.draft().set_field("label", "one hour of work"); TW._op("sling_table_open", table_id=ST.tables()[0].id)
print("message:", repr(O._S["message"]), "; the draft now:", O.draft().std.name, repr(O.draft().field("label")))

print("== 3 a file in kg")
import shutil; shutil.rmtree(lib); os.makedirs(lib)
d = {**T.TABLE, "name": "Kg table", "id": "kg", "units": {"mass": "kg", "length": "m"}, "slings": {"round_sling": {"rows": [{"wll": 500, "colour": "violet", "width": 40, "thickness": 6}, {"wll": 1000, "colour": "violet", "width": 45, "thickness": 6}], "lengths": [2]}}}
T._write(lib, d); BL.library(force=True)
sc, ld = T._load(); s = T._set_with_sling(ld); g = GN.graph(ld)
print("in use:", ST.in_use().name, "; Size list:", SS.size_choices("round_sling", ST.in_use()))
print("Size picked:", bpy.ops.fresing.gear_leg_set("EXEC_DEFAULT", node=s, wll="500"), T._node(ld, s))
g2 = LS.as_graph(LS.round_part_set(2, "round_sling", wll=2.0, length=4.0))
for n in g2.nodes:
    if n["kind"] == "round_sling": n.update(ST.stamped(n, "round_sling", 500.0))
r = LS.rate(g2); print("a set of two of these 0.5 t slings round a part is rated:", r.rating and r.rating / 1000, "t (weakest piece", r.weakest, ")", r.words[:160], r.problems)

print("== 4 sizes the list offers and the button refuses")
shutil.rmtree(lib); os.makedirs(lib)
lbs = [2650, 5000, 5300, 6300, 8400, 9000, 10600, 13200, 16800, 21200]
d = {**T.TABLE, "name": "US", "id": "us", "slings": {"round_sling": {"rows": [{"wll": round(x * .45359237 / 1000, 6), "colour": "green", "width": 40, "thickness": 6} for x in lbs], "lengths": [2]}}}
T._write(lib, d); BL.library(force=True)
no = 0
for r in ST.in_use().rows["round_sling"]:
    got = bpy.ops.fresing.gear_leg_set("EXEC_DEFAULT", node=s, wll=f"{r.wll:g}")
    if "FINISHED" not in got: no += 1; last = r.wll
print(f"{no} of {len(lbs)} rows cannot be picked, e.g. {last}")
O.start(None); O.new_table(); O.draft().std.name = "Heavy"
wm_f32 = __import__("struct"); f32 = lambda x: wm_f32.unpack("f", wm_f32.pack("f", x))[0]
O.draft().set_field("wll", f32(32.1)); O.draft().save(lib); BL.library(force=True)
std = next(t for t in ST.tables(True) if t.name == "Heavy"); prefs.get().sling_table = std.id
w = std.rows["round_sling"][-1].wll; print("typed 32.1 t in the window, saved as", w, "->", bpy.ops.fresing.gear_leg_set("EXEC_DEFAULT", node=s, wll=f"{w:g}"))

print("== 5 a broken file in the folder")
bad = os.path.join(lib, "Broken"); os.makedirs(bad)
open(os.path.join(bad, "Broken.json"), "w").write(json.dumps({**T.TABLE, "name": "Broken"}).replace('"wll": 5', '"wll": 5' + "0" * 400))
try: BL.library(force=True); print("library read")
except Exception as e: print("the whole library (cranes too) raises:", type(e).__name__, e)
shutil.rmtree(bad); BL.library(force=True)

print("== 6 what one redraw of the window writes")
n = []; real = L.writable; L.writable = lambda p: (n.append(p), real(p))[1]
O._folder_items(None, None); O._g_folder(None); print("probe files made in the Lifting equipment folder per redraw of Save to:", len(n)); L.writable = real
