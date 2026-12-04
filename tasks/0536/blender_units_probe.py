"""Task 0536: what Blender 5.2.3's own unit system shows and reads back (bpy as a module, no app).

Run: ~/venv/bin/python tasks/0536/blender_units_probe.py
Prints how a stored length (metres) is shown and how typed text is read, for Metric / Imperial, length units,
Separate Units and Unit Scale – the facts the study's typing section stands on.
"""
import bpy
from bpy.utils import units as U

sc = bpy.context.scene
us = sc.unit_settings


def show(v, cat="LENGTH", prec=3, sep=False):
    sysname = us.system
    return U.to_string(sysname, cat, v * us.scale_length, precision=prec, split_unit=sep,
                       compatible_unit=False)


def read(text, cat="LENGTH", main="MILLIMETERS"):
    try:
        # str_ref_unit = the unit a bare number is taken in (Blender uses the field's display unit)
        return U.to_value(us.system, cat, text, str_ref_unit=main) / us.scale_length
    except Exception as e:  # noqa: BLE001
        return f"refused: {type(e).__name__}: {e}"


print("Blender", bpy.app.version_string)
for system, lu, scale in (("METRIC", "MILLIMETERS", 1.0), ("METRIC", "METERS", 1.0), ("IMPERIAL", "INCHES", 1.0),
                          ("IMPERIAL", "FEET", 1.0), ("IMPERIAL", "INCHES", 0.001)):
    us.system = system
    us.length_unit = lu
    us.scale_length = scale
    print(f"\n== system {system}, length unit {lu}, unit scale {scale}")
    for v in (0.0125, 0.6858, 12.5, 1234.5):
        print(f"  {v} m shown: {show(v)!r}   separate units: {show(v, sep=True)!r}")
    ref = {"MILLIMETERS": "mm", "METERS": "m", "INCHES": "in", "FEET": "ft"}[lu]
    for t in ("300", "1.5 m", "2 ft 3 in", "2' 3\"", "2ft3in", "27in", "1/2 in", "300 mm + 2 in", "2,5", "1 500",
              "2 ft 3.5 in", "3 yd", "10 mi", "0.5 thou"):
        print(f"  typed {t!r:16} -> {read(t, main=ref)!r} m")
    us.scale_length = 1.0

# mass / velocity / angle categories that Blender knows
us.system = "IMPERIAL"
for cat, v in (("MASS", 1000.0), ("VELOCITY", 2.5), ("ACCELERATION", 9.81), ("ROTATION", 0.5), ("TEMPERATURE", 293.15)):
    try:
        print(f"IMPERIAL {cat} {v}: {U.to_string('IMPERIAL', cat, v, precision=3)!r}")
    except Exception as e:  # noqa: BLE001
        print(f"IMPERIAL {cat}: {e}")
us.system = "METRIC"
for cat, v in (("MASS", 1000.0), ("VELOCITY", 2.5), ("ROTATION", 0.5)):
    print(f"METRIC {cat} {v}: {U.to_string('METRIC', cat, v, precision=3)!r}")
print("categories:", sorted(U.categories.__dict__.keys() if hasattr(U.categories, '__dict__') else dir(U.categories)))
print("unit_settings enums:", {p.identifier: [i.identifier for i in p.enum_items] for p in us.bl_rna.properties
                               if p.type == 'ENUM'})
