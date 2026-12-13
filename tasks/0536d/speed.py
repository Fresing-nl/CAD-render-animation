"""Task 0536d step 6: what a shown field costs a panel draw (bpy module, no window): 20 shown fields read as a panel
reads them (the twin's getter, ``units_fields.name_of`` + ``label`` as ``units_fields.prop`` does) against the 20
stored settings read directly. ~/venv/bin/python tasks/0536d/speed.py"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import bpy  # noqa: E402,F401
import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import units_fields as F  # noqa: E402
from fresing_render.core import units as U  # noqa: E402

s = bpy.context.scene.fresing
FIELDS = [(s, k) for k in ("sea_depth", "sea_clarity", "water_level", "props_far", "small_part_mm", "out_bleed_mm",
                           "light_rotation", "sun_elevation")]
FIELDS += [(s.cnc, k) for k in ("rapid_x", "rapid_y", "rapid_z", "x_travel_from", "x_travel_to", "accel_x")]
FIELDS += [(s.lifting, k) for k in ("clearance_m", "clear_machine_m", "clear_structure_m", "zone_margin",
                                    "path_clearance")]
FIELDS += [(s.weather, "vessel_speed")]
assert len(FIELDS) == 20
N = 2000
for name, ch in (("Metric", U.METRIC_CHOICE), ("Imperial", U.IMPERIAL_CHOICE)):
    U.set_current(ch)
    t = time.perf_counter()
    for _ in range(N):
        for o, k in FIELDS:
            getattr(o, k)
    plain = (time.perf_counter() - t) / N * 1000
    t = time.perf_counter()
    for _ in range(N):
        for o, k in FIELDS:
            tw = F.name_of(o, k)
            getattr(o, tw)
            info = F.TWINS[f"{type(o).__name__}.{tw}"]
            F.label("Text", info[1], info[2])
    shown = (time.perf_counter() - t) / N * 1000
    print(f"[0536d] {name}: 20 stored settings read {plain:.3f} ms, 20 shown fields (twin + label) {shown:.3f} ms, "
          f"+{shown - plain:.3f} ms a draw")
