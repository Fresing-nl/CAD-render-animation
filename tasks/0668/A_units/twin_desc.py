import os, sys, tempfile, re
sys.path.insert(0, "/home/user/CAD-render-animation")
d = tempfile.mkdtemp()
for k in ("FRESING_UNITS_FILE", "FRESING_SETTINGS_FILE", "FRESING_USAGE_FILE"):
    os.environ[k] = os.path.join(d, k + ".json")
import bpy, fresing_render
fresing_render.register()
from fresing_render.blender import units_fields as F
for full in sorted(F.TWINS):
    if full.endswith("_i"): continue
    cls_name, tw = full.split(".")
    cls = bpy.types.PropertyGroup.bl_rna_get_subclass_py(cls_name)
    p = cls.bl_rna.properties[tw]
    desc = p.description
    hits = re.findall(r"[\d.,]+ ?(?:mm|m|t|kN|kg|cm|km|m/s|knots|°)\b(?![a-z])|\b(?:in metres|in mm|in m|in t|metres|millimetres|tonnes)\b", desc)
    if hits:
        print(f"{full}: {hits} || {desc[:200]}")
