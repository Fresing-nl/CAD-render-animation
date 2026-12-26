"""0668 G (0508): the Assets window's pictures of Fresing's own props are put into Blender's preview icons as straight
RGBA; CLAUDE.md section 8 (study 0481): such icons are drawn PREMULTIPLIED – soft edges come out too light.
Counts the edge pixels whose colour is above their alpha (impossible in premultiplied form). bpy module.
Run: ~/venv/bin/python tasks/0668/FG_screens_assets/icon_premul.py"""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
import numpy as np
import bpy
import fresing_render
from fresing_render.blender import asset_pictures as A
bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
for code in ("PALLET", "CONTAINER"):
    try:
        img = A.image("prop", code, wait=True)
    except Exception as exc:  # noqa: BLE001
        print(code, "not made:", exc); continue
    if img is None:
        print(code, "no picture"); continue
    a = img[..., 3]
    soft = (a > 0.02) & (a < 0.98)
    over = soft & (img[..., :3].max(axis=2) > a + 1e-3)
    print(f"prop {code}: {img.shape[0]} px, soft edge pixels {int(soft.sum())}, of them colour > alpha (straight, "
          f"not premultiplied) {int(over.sum())}")
