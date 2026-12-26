"""Task 0536: the cost of a "shown" setting – a FloatProperty with get/set that shows a stored SI value in the user's
unit (route B) – against a plain FloatProperty. bpy as a module. Run: ~/venv/bin/python tasks/0536/view_prop_cost.py"""
import time
import bpy

FACTOR = {"m": 1.0, "ft": 0.3048}
UNIT = {"distance": "ft"}


def _get(self):
    return self.depth / FACTOR[UNIT["distance"]]


def _set(self, v):
    self.depth = v * FACTOR[UNIT["distance"]]


class FRU_G(bpy.types.PropertyGroup):
    depth: bpy.props.FloatProperty(default=124.0)                                  # stored, metres, as today
    depth_shown: bpy.props.FloatProperty(get=_get, set=_set, precision=1)          # what the panel draws


bpy.utils.register_class(FRU_G)
bpy.types.Scene.fru = bpy.props.PointerProperty(type=FRU_G)
g = bpy.context.scene.fru
N = 100000
t = time.perf_counter()
for _ in range(N):
    g.depth
plain = (time.perf_counter() - t) / N * 1e6
t = time.perf_counter()
for _ in range(N):
    g.depth_shown
shown = (time.perf_counter() - t) / N * 1e6
g.depth_shown = 100.0
print(f"plain read {plain:.2f} µs, shown read {shown:.2f} µs; typed 100 ft -> stored {g.depth:.4f} m; "
      f"shown again {g.depth_shown:.3f} ft")
UNIT["distance"] = "m"
print(f"after a switch to m (no write to the project): shown {g.depth_shown:.4f}, stored {g.depth:.4f}")
