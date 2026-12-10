"""Task 0586 (trial only): what a background Blender 5.2.3 on a macOS arm64 runner can do.

Cycles devices (Metal?), a tiny Cycles still on the CPU and on Metal, EEVEE in the background, the app's own STEP
import + Build, the helper processes (spawn), where Blender keeps its files. Prints one "[PROBE]" line per finding.
    Blender -b --factory-startup --python tools/trial_0586/probe_background.py
"""
import os
import platform
import sys
import tempfile
import time
import traceback

import addon_utils
import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = tempfile.mkdtemp(prefix="fr_probe_")
OK = []


def say(*a):
    print("[PROBE]", *a, flush=True)


def step(name, gpu=False):
    def deco(fn):
        if (os.environ.get("PROBE", "cpu") == "metal") != gpu:
            return fn
        t0 = time.time()
        try:
            r = fn()
            say(f"OK   {name} ({time.time() - t0:.1f} s){': ' + str(r) if r is not None else ''}")
            OK.append(True)
        except Exception as e:      # noqa: BLE001 – a probe records everything
            say(f"FAIL {name} ({time.time() - t0:.1f} s): {type(e).__name__}: {e}")
            traceback.print_exc()
            OK.append(False)
        return fn
    return deco


say("Blender", bpy.app.version_string, "Python", sys.version.split()[0], platform.platform(), platform.machine(),
    "cores", os.cpu_count())
say("binary_path", bpy.app.binary_path)
say("sys.executable", sys.executable)
for kind in ("CONFIG", "SCRIPTS", "EXTENSIONS", "DATAFILES"):
    say("user_resource", kind, bpy.utils.user_resource(kind))
say("tempdir", bpy.app.tempdir, "home", os.path.expanduser("~"))
say("gpu backend", getattr(bpy.app, "build_options", None) and "", os.environ.get("BLENDER_USER_RESOURCES"))


def _devices_impl():
    addon_utils.enable("cycles", default_set=True)
    cp = bpy.context.preferences.addons["cycles"].preferences
    found = {}
    for t in ("METAL", "CUDA", "OPTIX", "HIP", "ONEAPI"):
        try:
            cp.compute_device_type = t
            cp.refresh_devices()
            devs = [(d.name, d.type) for d in cp.devices if d.type == t]
            found[t] = devs
        except TypeError as e:
            found[t] = f"not offered ({e})"
    return found


@step("enable Cycles + list devices")
def _devices_cpu():
    return _devices_impl()


@step("enable Cycles + list devices (metal run)", gpu=True)
def _devices_gpu():
    return _devices_impl()




def _use_metal():
    addon_utils.enable("cycles", default_set=True)
    cp = bpy.context.preferences.addons["cycles"].preferences
    cp.compute_device_type = "METAL"
    cp.refresh_devices()
    names = []
    for d in cp.devices:
        d.use = d.type == "METAL"
        if d.use:
            names.append(d.name)
    if not names:
        raise RuntimeError("no Metal device offered to Cycles")
    return names


def _scene(engine, device="CPU", res=64, samples=16):
    bpy.ops.wm.read_factory_settings(use_empty=False)
    if device == "GPU":
        _use_metal()
    sc = bpy.context.scene
    sc.render.engine = engine
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    if engine == "CYCLES":
        sc.cycles.device = device
        sc.cycles.samples = samples
    sc.render.filepath = os.path.join(OUT, f"{engine}_{device}.png")
    return sc


@step("Cycles CPU 64 px still")
def _cpu():
    _scene("CYCLES", "CPU")
    bpy.ops.render.render(write_still=True)
    return os.path.getsize(bpy.context.scene.render.filepath)


@step("Cycles Metal 64 px still (the first Metal render compiles Cycles' kernels)", gpu=True)
def _metal():
    _scene("CYCLES", "GPU")
    names = _use_metal()
    bpy.ops.render.render(write_still=True)
    return f"{names}, {os.path.getsize(bpy.context.scene.render.filepath)} bytes"


@step("EEVEE 64 px still in the background", gpu=True)
def _eevee():
    _scene("BLENDER_EEVEE")
    bpy.ops.render.render(write_still=True)
    return os.path.getsize(bpy.context.scene.render.filepath)


@step("gpu module")
def _gpu():
    import gpu
    return f"{gpu.platform.backend_type_get()} / {gpu.platform.renderer_get()} / {gpu.platform.vendor_get()}"


@step("OpenCascade from the installed extension's wheels")
def _occ():
    mods = [m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")]
    if not mods:
        raise RuntimeError("extension not installed")
    addon_utils.enable(mods[0], default_set=True)
    from OCP.STEPControl import STEPControl_Reader  # noqa: F401
    import manifold3d
    return f"{mods[0]}, manifold {getattr(manifold3d, '__version__', '?')}"


@step("multiprocessing start method")
def _mp():
    import multiprocessing as mp
    return mp.get_start_method(allow_none=True) or mp.get_start_method()


@step("FBX import path (Blender converts it in a child process)")
def _fbx():
    import importlib
    mods = [m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")]
    mr = importlib.import_module(mods[0] + ".importer.mesh_reader")
    bpy.ops.wm.read_factory_settings(use_empty=False)
    fbx = os.path.join(OUT, "cube.fbx")
    bpy.ops.export_scene.fbx(filepath=fbx)
    out = tempfile.mkdtemp(prefix="fr_fbx_")
    glb = mr.convert_with_blender(fbx, out, bpy.app.binary_path, "an FBX file")
    return f"{os.path.basename(glb)} {os.path.getsize(glb)} bytes"


@step("memory numbers the app reads (free memory, peak memory)")
def _mem():
    import importlib
    mods = [m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")]
    sr = importlib.import_module(mods[0] + ".importer.step_reader")
    cp = importlib.import_module(mods[0] + ".core.clash_pool")
    hv = importlib.import_module(mods[0] + ".pccheck.heavy")
    import resource
    return (f"step_reader._free_memory={sr._free_memory()}, clash_pool.free_memory={cp.free_memory()}, "
            f"heavy.peak_memory_mb={hv.peak_memory_mb():.0f}, ru_maxrss={resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}")


@step("Cycles CPU vs Metal on a 256 px scene, 64 samples (kernels already compiled)", gpu=True)
def _speed():
    times = {}
    for dev in ("CPU", "GPU"):
        _scene("CYCLES", dev, res=256, samples=64)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        times[dev] = round(time.time() - t0, 1)
    return times


say("RESULT", f"{sum(OK)}/{len(OK)}")
