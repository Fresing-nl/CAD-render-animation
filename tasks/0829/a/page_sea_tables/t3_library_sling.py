"""0829a: a sling taken from the library (its own WLL, kg/m) given another Size from the table. Run: ~/venv/bin/python t3_library_sling.py"""
import os, sys, tempfile
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R]
from fresing_render.core import sling_standard as SS, lifting_set as LS, lifting_library as LL
std = SS.BUILTIN if hasattr(SS, "BUILTIN") else SS.builtin()
item = {"schema": 1, "kind": "round_sling", "name": "Our 1 t sling", "id": "abc", "wll": {"straight": 1.0}, "rigging": {"mass_per_m": 0.3}, "units": {"mass": "t", "length": "m"}}
look = lambda ref: item if ref == "Our 1 t sling" else None
n = {"kind": "round_sling", "ref": "Our 1 t sling", "length": 4.0}
a = LS.numbers(n, look); s = SS.stamp(n, "round_sling", 10.0, std, length=4.0); b = LS.numbers(s, look)
print("library sling:", a.wll, "kg; after Size 10 t:", s, "->", b.wll, "kg; mass per m", a.mass_per_m, "->", b.mass_per_m)
m = {"kind": "round_sling", "wll": 1.0, "mass_per_m": 0.3, "length": 4.0}
c = LS.numbers(SS.stamp(m, "round_sling", 10.0, std, length=4.0), look); d = LS.numbers({"kind": "round_sling", "wll": 10.0, "length": 4.0}, look)
print("own kg/m kept when the size goes 1 -> 10 t:", c.mass_per_m, "kg/m; the app's own for 10 t:", d.mass_per_m)
