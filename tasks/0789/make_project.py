"""The study's test project: the public test crane, its boom going up, with files OUTSIDE the project: a sky photo
(made up here), a logo, music and a font. Run in the real Blender with the app installed ("the work PC"):
    blender --background --python make_project.py -- <folder> <frames> [width]"""
import importlib, os, struct, sys, types
import numpy as np
import bpy

folder, frames = sys.argv[sys.argv.index("--") + 1:][:2]
PKG = "bl_ext.user_default.fresing_render"
importlib.import_module(PKG) if hasattr(bpy.types.Scene, "fresing") else importlib.import_module(PKG).register()
mod = lambda n: importlib.import_module(f"{PKG}.{n}")
tour, crane = mod("blender.tour"), mod("blender.tour_sets.crane")
lib = os.path.join(folder, "library elsewhere é")
os.makedirs(lib, exist_ok=True)


def write_hdr(path, w=1024, h=512):
    v, u = np.mgrid[0:h, 0:w]
    sky = np.clip(1.2 - v / h, 0.15, 1.2)[..., None] * np.array([0.55, 0.75, 1.0])
    sky[v > h * 0.55] = (0.25, 0.22, 0.18)
    sun = np.exp(-((u - w * 0.3) ** 2 + (v - h * 0.25) ** 2) / 60.0)[..., None] * 60.0
    px = sky + sun + 0.05 * np.sin(u / 9.0)[..., None] * np.array([1.0, 0.3, 0.1])
    px = np.clip(px, 1e-4, None)
    m = px.max(axis=2)
    man, ex = np.frexp(m)
    rgbe = np.zeros((h, w, 4), np.uint8)
    rgbe[..., :3] = np.clip(px * (man / m)[..., None] * 256, 0, 255)
    rgbe[..., 3] = ex + 128
    with open(path, "wb") as fh:
        fh.write(b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n" + f"-Y {h} +X {w}\n".encode() + rgbe.tobytes())
    return path


sc = bpy.context.scene
s = sc.fresing
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "Test crane.blend"))
assert bpy.ops.fresing.import_step(filepath=os.path.join(os.path.dirname(mod("blender.tour").__file__), "..", "data",
                                                         "test_crane_a.step"), quality="draft") == {"FINISHED"}
b = types.SimpleNamespace(scene=sc, s=s, root=None, out=folder, models=[])
tour._boom_joint(sc)
cam = mod("blender.cameras").add_camera(sc, "ISO", 50.0, "View")
sc.camera = cam
s.hdri_path = write_hdr(os.path.join(lib, "sky photo.hdr"))
s.background = "HDRI"
s.brand_logo = crane._logo(os.path.join(lib, "logo.png"))
a = tour._animation(b, "Boom up")
tour._joint_step(a, "Boom", 0.0, int(frames) / 25.0 - 0.041, 0.6)
a.quality, a.out_resolution, a.video = "draft", "preview", "MP4"
a.fin_logo = "BOTTOM_RIGHT" if "BOTTOM_RIGHT" in a.bl_rna.properties["fin_logo"].enum_items else \
    [e.identifier for e in a.bl_rna.properties["fin_logo"].enum_items if e.identifier != "NONE"][0]
a.music_on, a.music_file = True, crane._music(os.path.join(lib, "music.wav"))
s.out_resolution = "tiny"
s.out_folder = os.path.join(folder, "renders")
mod("blender.queue").add_job(sc, "ANIMATION", animation="Boom up", quality="draft")
mod("blender.queue").add_job(sc, "STILL", quality="draft")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "Test crane.blend"))
print("MADE", [(j.kind, j.label) for j in s.queue], sc.camera)
print(mod("blender.server_link").outside(), mod("blender.server_link").versions())
