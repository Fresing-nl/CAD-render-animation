"""0668: after the add-on registers, is every Blender class a module defines registered?
(Classes the registry never sees: a module without CLASSES / PANELS, or a class left out of its tuple.)
Run: ~/venv/bin/python tasks/0668/I_wave0/unregistered_classes.py"""
import importlib, inspect, os, pkgutil, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
import bpy
import fresing_render
fresing_render.register()
import fresing_render.blender as B
KINDS = (bpy.types.Operator, bpy.types.Panel, bpy.types.Menu, bpy.types.UIList, bpy.types.PropertyGroup,
         bpy.types.AddonPreferences, bpy.types.Header, bpy.types.GizmoGroup, bpy.types.Macro)
missing = []
for m in pkgutil.walk_packages(B.__path__, B.__name__ + "."):
    try:
        mod = importlib.import_module(m.name)
    except Exception as e:
        print("import failed", m.name, e); continue
    for n, c in vars(mod).items():
        if inspect.isclass(c) and c.__module__ == mod.__name__ and issubclass(c, KINDS) and c not in KINDS:
            if getattr(c, "is_registered", False) or "bl_rna" in c.__dict__:
                continue
            # a mixin/base class without an idname is fine
            if not (getattr(c, "bl_idname", "") or issubclass(c, bpy.types.PropertyGroup)):
                continue
            missing.append(f"{m.name}.{n}  ({c.__mro__[1].__name__})")
print(len(missing), "classes defined but not registered")
for x in missing: print(" ", x)
