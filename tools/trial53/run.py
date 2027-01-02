"""In a dedicated Blender. Measure one camera change per completed viewport draw callback."""
import importlib
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import time
import traceback
import zlib

import bpy
import gpu
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from results import LEVELS, cases, clean_time, key, rates

clock = time.perf_counter
APP = "bl_ext.user_default.fresing_render"


def png(path, rgba):
    # The viewport is already display-referred. Don't apply another view transform.
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag+data))
    h, w, _ = rgba.shape
    header = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    scan = b"".join(b"\0"+row[:, :3].tobytes() for row in rgba[::-1])
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(scan, 2)) + chunk(b"IEND", b""))


def capture(crop=False):
    x, y, w, h = gpu.state.viewport_get()
    if crop:
        x, y = x + w//2 - 160, y + h//2 - 80
        w, h = 320, 160
    buf = gpu.state.active_framebuffer_get().read_color(x, y, w, h, 4, 0, "UBYTE")
    buf.dimensions = w*h*4
    return np.frombuffer(buf, dtype=np.uint8).reshape(h, w, 4).copy()


def memory():
    try:
        # Only attribute a reading on single-NVIDIA machines.
        out = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                      timeout=3, creationflags=subprocess.CREATE_NO_WINDOW)
        return int(out.strip())
    except (OSError, ValueError, subprocess.SubprocessError, AttributeError):
        return None


def restore_textures(package):
    # The made place refers to the extension's public ground images on the build PC.
    # Resolve them only in this copy of the app, before a viewport is timed.
    data = (package/"data").resolve()
    for image in bpy.data.images:
        if image.source != 'FILE' or image.packed_file or not image.filepath:
            continue
        _, marker, rel = image.filepath.replace(chr(92), "/").rpartition("/fresing_render/data/")
        if not marker:
            continue
        target = (data/rel).resolve()
        if not target.is_relative_to(data) or not target.is_file():
            raise RuntimeError("Missing trial texture " + image.name)
        image.filepath = str(target)
        image.reload()


def verify(version, root):
    if tuple(map(int, version.split("."))) != bpy.app.version:
        raise RuntimeError("Unexpected Blender version")
    if APP not in bpy.context.preferences.addons or not hasattr(bpy.context.scene, "fresing"):
        raise RuntimeError("Fresing Render did not start")
    for kind in ("CONFIG", "EXTENSIONS", "SCRIPTS"):
        if not Path(bpy.utils.user_resource(kind)).resolve().is_relative_to(root.resolve()):
            raise RuntimeError("Settings outside this trial")
    scene = bpy.context.scene
    if len(scene.objects) != scene["trial_count"] or not scene.objects.get("Small text"):
        raise RuntimeError("The shared village did not load completely")
    if version == "5.3.1":
        prop = scene.cycles.bl_rna.properties["preview_denoising_upscale_quality"]
        if tuple(prop.enum_items.keys()) != LEVELS:
            raise RuntimeError("DLSS levels changed")


class Trial:
    def __init__(self, version, backend, folder):
        self.version, self.backend, self.folder = version, backend, folder
        self.todo = list(cases(version, backend))
        self.handle = self.error = self.pending = None
        self.scene = bpy.context.scene
        self.mode = None
        self.lock = importlib.import_module(APP + ".blender.lock")
        bpy.app.handlers.undo_post.append(self.interrupt)
        bpy.app.handlers.redo_post.append(self.interrupt)

    def interrupt(self, *_):
        self.error = "Undo or redo during the trial"

    def write(self, **data):
        name = key(self.version, self.backend, self.mode)
        temp = self.folder/(name+".tmp")
        temp.write_text(json.dumps(data), encoding="utf-8")
        temp.replace(self.folder/(name+".json"))
        print(name, data, flush=True)

    def start(self):
        self.window = bpy.context.window_manager.windows[0]
        self.area = max((a for a in self.window.screen.areas if a.type == "VIEW_3D"),
                        key=lambda a: a.width * a.height)
        self.space = self.area.spaces.active
        self.region = next(r for r in self.area.regions if r.type == "WINDOW")
        self.space.overlay.show_overlays = False
        self.space.shading.color_type = "MATERIAL"
        self.space.show_gizmo = False
        self.space.region_3d.view_perspective = 'PERSP'
        self.space.lens = 50
        self.space.clip_end = 2000
        self.handle = bpy.types.SpaceView3D.draw_handler_add(self.draw, (), 'WINDOW', 'POST_PIXEL')

    def begin(self):
        while self.todo:
            self.mode = self.todo.pop(0)
            if gpu.platform.backend_type_get() != self.backend:
                self.write(skip="Backend unavailable. Actual backend " + gpu.platform.backend_type_get())
                continue
            live = self.mode != "Plain"
            if self.mode in ("Plain", "Live"):
                header = importlib.import_module(APP + ".blender.ui_header")
                header.apply_preview(self.scene, self.space, live)
            c = self.scene.cycles
            prefs = bpy.context.preferences.addons["cycles"].preferences
            if live and c.device != 'GPU':
                self.write(skip="Cycles found no graphics card")
                continue
            if self.mode in LEVELS:
                if not prefs.has_dlss_gpu_devices():
                    self.write(skip="DLSS unavailable on this device or driver")
                    continue
                c.preview_denoiser = 'DLSS'
                c.preview_denoising_upscale_quality = self.mode
                if c.preview_denoiser != "DLSS" or c.preview_denoising_upscale_quality != self.mode:
                    self.write(skip="Cycles rejected this DLSS setting")
                    continue
            self.times = {"turn": [], "pan": []}
            self.photos, self.samples = {}, []
            self.phase, self.start_time = "warm", clock()
            self.last_sample = -1
            self.size = None
            self.position(0, 0)
            return True
        return False

    def position(self, angle, shift):
        view = self.space.region_3d
        view.view_location = (shift, 0, self.scene["trial_target"])
        view.view_distance = math.hypot(14, 2.1)
        view.view_rotation = Vector((-math.sin(angle), math.cos(angle), -.15)).to_track_quat('-Z', 'Y')
        self.pending = self.phase
        self.area.tag_redraw()

    def draw(self):
        if not self.pending or bpy.context.region != self.region:
            return
        try:
            x, y, w, h = gpu.state.viewport_get()
            if self.pending in self.times:
                # As in the app's PC check, wait for the card to finish this redraw.
                gpu.state.active_framebuffer_get().read_color(x, y, 1, 1, 4, 0, "UBYTE")
            now = clock()
            size = (w, h)
            if self.size and self.size != size:
                raise RuntimeError("View resized during the test")
            self.size = size
            if self.pending in self.times:
                self.times[self.pending].append(now)
            elif self.pending in ("moving", "still"):
                self.photos[self.pending] = capture()
            elif self.pending == "rest":
                self.samples.append((now - self.start_time, capture(True)[:, :, :3].astype(np.float32)))
            self.pending = None
        except Exception:
            self.error = traceback.format_exc()

    def finish_mode(self):
        if any(len(frames) < 2 for frames in self.times.values()):
            self.write(skip="Too few frames")
            return
        if (any(img[::8, ::8, :3].std(axis=(0, 1)).max() < 5 for img in self.photos.values())
                or np.array_equal(self.photos["moving"], self.photos["still"])):
            self.write(skip="Empty or unchanged frame")
            return
        used = memory()
        for phase, picture in self.photos.items():
            png(self.folder/(key(self.version, self.backend, self.mode)+"-"+phase+".png"), picture)
        self.write(**rates(self.times, self.motion_start),
                   size="%d × %d" % self.size, screen=[self.window.width, self.window.height],
                   memory_mib=used, clean_s=clean_time(self.samples),
                   renderer=gpu.platform.renderer_get(), denoiser=self.scene.cycles.preview_denoiser)

    def tick(self):
        if self.error:
            raise RuntimeError(self.error)
        if self.lock.ON[0] or len(bpy.context.window_manager.windows) != 1:
            raise RuntimeError("Client view or window count changed")
        if self.handle is None:
            self.start()
            return self.begin()
        if (bpy.context.scene != self.scene
                or self.area.type != 'VIEW_3D' or self.space != self.area.spaces.active):
            raise RuntimeError("Window or scene changed")
        if self.pending:
            if clock() - self.start_time > 25:
                raise RuntimeError("Viewport stopped drawing")
            return True
        t = clock() - self.start_time
        if self.phase == "warm" and t < (2 if self.mode == "Plain" else 4):
            return True
        if self.phase == "warm":
            self.phase, self.start_time, t = "turn", clock(), 0
            self.motion_start = self.start_time
        if self.phase in self.times and t >= 4:
            self.phase = "pan" if self.phase == "turn" else "moving"
            self.start_time, t = clock(), 0
        if self.phase == "turn":
            self.position(.58*math.sin(math.pi*t/2), 0)
        elif self.phase == "pan":
            self.position(0, 2*math.sin(math.pi*t/2))
        elif self.phase == "moving":
            if "moving" not in self.photos:
                self.position(0, .35)
            else:
                self.phase, self.start_time = "rest", clock()
                self.position(0, 0)
        elif self.phase == "rest":
            if t >= (1 if self.mode == "Plain" else 7):
                self.phase = self.pending = "still"
                self.area.tag_redraw()
            elif t - self.last_sample >= .2:
                self.last_sample = t
                self.pending = "rest"
                self.area.tag_redraw()
        else:
            self.finish_mode()
            return self.begin()
        return True

    def timer(self):
        try:
            if self.tick():
                return .001 if self.phase != "rest" else .025
        except Exception:
            traceback.print_exc()
            if self.mode:
                self.write(skip="Test interrupted. See run log.")
        if self.handle:
            bpy.types.SpaceView3D.draw_handler_remove(self.handle, 'WINDOW')
        for hooks in (bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
            if self.interrupt in hooks:
                hooks.remove(self.interrupt)
        bpy.ops.wm.quit_blender()
        return None


if __name__ == "__main__":
    version, backend, output = sys.argv[sys.argv.index("--")+1:]
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"Village.blend"), load_ui=False, use_scripts=False)
    verify(version, HERE / version)
    bpy.context.preferences.view.show_splash = False
    restore_textures(Path(importlib.import_module(APP).__file__).parent)
    if backend == "CHECK":
        print("Verified", version, bpy.context.scene["trial_count"], flush=True)
        (Path(output)/(version+".ok")).write_text(version)
    else:
        trial = Trial(version, backend, Path(output))
        bpy.app.timers.register(trial.timer, first_interval=2)
