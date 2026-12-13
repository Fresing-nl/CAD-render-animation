"""List every shown twin's stored setting: name, unit/subtype, description - to spot a wrong stored unit."""
import os, sys, tempfile
sys.path.insert(0, "/home/user/CAD-render-animation")
d = tempfile.mkdtemp()
for k in ("FRESING_UNITS_FILE", "FRESING_SETTINGS_FILE", "FRESING_USAGE_FILE"):
    os.environ[k] = os.path.join(d, k + ".json")
import bpy, fresing_render
fresing_render.register()
from fresing_render.blender import units_fields as F
seen = set()
for full, (key, kind, stored) in sorted(F.TWINS.items()):
    cls_name = full.split(".")[0]
    if (cls_name, key) in seen: continue
    seen.add((cls_name, key))
    cls = bpy.types.PropertyGroup.bl_rna_get_subclass_py(cls_name)
    p = cls.bl_rna.properties[key]
    print(f"{cls_name}.{key} | kind={kind} stored={stored} | unit={p.unit} sub={p.subtype} def={p.default:g} "
          f"| {p.name} | {p.description[:90]}")
