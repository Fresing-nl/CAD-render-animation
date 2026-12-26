"""0829a: a company's sling table (core, no Blender). Run: ~/venv/bin/python t1_tables_core.py"""
import json, os, sys, tempfile
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path.insert(0, R)
from fresing_render.core import sling_standard as SS, sling_draft as SD, lifting_library as LL, lifting_set as LS

def tab(rows, units=None, **k):
    d = {"format": "fresing-lifting-equipment", "format_version": "1.1", "kind": "sling_standard", "name": "T", "id": "t",
         "version": 1, "slings": {"round_sling": {"rows": rows, "lengths": [6, 12]}}}
    if units: d["units"] = units
    d.update(k); return d
def row(w, c="green", **k): return {"wll": w, "colour": c, "width": 50, "thickness": 6, **k}

print("== A units of the file")
for u, w, real in (({"mass": "kg", "length": "m"}, 500, .5), ({"mass": "lb", "length": "ft"}, 900, 900 * .45359237 / 1000)):
    it = LL.from_data(tab([row(w)], u)); s = SS.read(it.data)
    n = SS.stamp({"kind": "round_sling"}, "round_sling", w, s, length=s.lengths["round_sling"][0])
    print(f"file says {u}, wll {w}: refusals {it.problems}, warnings {it.warnings + s.warnings}; true {real:.3f} t; "
          f"app's rating number {LS.numbers(n).wll:.0f} kg; length 6 {u['length']} -> {LS.numbers(n).length} m")
# control: a shackle-like item with the same units is converted
it = LL.from_data({"format": "fresing-lifting-equipment", "format_version": "1.0", "kind": "sling", "name": "x", "wll": 500, "units": {"mass": "kg", "length": "m"}})
print("control: any other gear file, wll 500 kg ->", LS._item_numbers(it.data)["wll"], "t")

print("== B broken files")
with tempfile.TemporaryDirectory() as t:
    for name, txt in {"huge int wll": json.dumps(tab([row(1)])).replace('"wll": 1,', '"wll": 1' + "0" * 400 + ","),
                      "1e999": json.dumps(tab([row(1)])).replace('"wll": 1,', '"wll": 1e999,'),
                      "NaN": json.dumps(tab([row(1)])).replace('"wll": 1,', '"wll": NaN,'),
                      "huge version": json.dumps(tab([row(1)])).replace('"version": 1', '"version": 1' + "0" * 400),
                      "deep": "[" * 100000, "half": json.dumps(tab([row(1)]))[:90], "empty": "", "bin": "\x00\x01"}.items():
        d = os.path.join(t, "lib_" + name.replace(" ", "_"), "T"); os.makedirs(d)
        open(os.path.join(d, "T.json"), "w").write(txt)
        try:
            its = LL.list_items(os.path.dirname(d), None); print(f"{name}: listed, {[p[:90] for p in its[0].problems]}")
            if not its[0].problems: SS.read(its[0].data)
        except BaseException as e: print(f"{name}: RAISES {type(e).__name__}: {str(e)[:80]}")

print("== C two people, same name / same table")
with tempfile.TemporaryDirectory() as t:
    a = SD.new_draft(); a.set_field("label", "ANNA"); pa = a.save(t)
    b = SD.new_draft(); b.set_field("label", "BOB"); pb = b.save(t)
    got = [SS.read(i.data) for i in LL.list_items(t, None)]
    print("two new tables, default name 'My slings', ids differ:", a.std.id != b.std.id, "-> same file:", pa == pb, "; tables left:", [(g.id == b.std.id, g.rows["round_sling"][0].label) for g in got])
with tempfile.TemporaryDirectory() as t:
    a = SD.new_draft("Co"); a.save(t)
    x = SD.from_standard(SS.read(LL.list_items(t, None)[0].data)); y = SD.from_standard(SS.read(LL.list_items(t, None)[0].data))
    for _ in range(3): x.set_field("width", x.field("width") + 1); x.save(t)
    y.set_field("thickness", 9); y.save(t); s = SS.read(LL.list_items(t, None)[0].data)
    print(f"X saved v2..v{x.std.version}, then Y (opened v1) saves: file is v{s.version}, X's width {x.field('width')} -> {s.rows['round_sling'][0].width}; no refusal, no word")
    n = SS.stamp({"kind": "round_sling", "wll": 1.0}, "round_sling", 1.0, x.std); print("sling stamped from X v4: newer offered?", SS.newer(n, [s]))
with tempfile.TemporaryDirectory() as t:
    a = SD.new_draft("Company A"); a.save(t)
    r = SD.from_standard(SS.read(LL.list_items(t, None)[0].data)); r.std.name = "Company B"; r.set_field("colour", "red"); r.save(t)
    got = [SS.read(i.data) for i in LL.list_items(t, None)]
    print("renamed to make 'a separate table':", [(g.name, g.version, g.id[:6]) for g in got], "choose(A's id) ->", SS.choose(got, a.std.id).name)
    n = SS.stamp({"kind": "round_sling", "wll": 1.0}, "round_sling", 1.0, got[0]); print("a sling from Company A is offered as newer:", SS.newer(n, got).name)

print("== D which table when there are two in one level")
def S(name, v): return SS.Standard(name, name, v, SS.the_builtin().rows, {}, level="company")
print("Alpha v1, Beta v2 ->", SS.choose([S("Alpha", 1), S("Beta", 2)]).name, "; Alpha saved twice more (v3) ->", SS.choose([S("Alpha", 3), S("Beta", 2)]).name)
print("chosen table's folder away ->", SS.choose([S("Alpha", 1)], "Gone").name)

print("== E a WLL with more than 6 figures")
w = 5300 * .45359237 / 1000
s = SS.read(tab([row(round(w, 6))]))
try: SS.stamp({}, "round_sling", float(f"{s.rows['round_sling'][0].wll:g}"), s); print("ok")
except SS.StandardError as e: print(f"row {round(w,6)} t (5300 lb); the menu's button sends '{w:g}':", e)
import struct
f32 = lambda x: struct.unpack("f", struct.pack("f", x))[0]
bad = [x / 10 for x in range(1, 1001) if abs(float(f"{f32(x/10):g}") - f32(x / 10)) >= 1e-6]
print("typed in the window (32-bit) with one decimal, not pickable afterwards:", len(bad), "of 1000, from", bad[:3])
print("== F labels / stamps")
print(SS.size_choices("round_sling", SS.read(tab([row(2, "green", label="5 t")]))))
