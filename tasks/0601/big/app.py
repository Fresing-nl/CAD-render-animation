"""Shared set-up: Blender as a Python module with Fresing Render registered (as tests/demo_made.py does)."""
import os, sys, time
REPO = os.environ.get("FRESING_REPO", "/home/user/CAD-render-animation")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, REPO)
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import fresing_render  # noqa: E402


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import ops_import
    ops_import.use_cache_root(os.path.join(HERE, "cache"))      # the stored imports stay in the scratchpad


def rss_gb():
    with open("/proc/self/status") as fh:
        for line in fh:
            if line.startswith("VmRSS"):
                return round(int(line.split()[1]) / 2**20, 2)
    return 0.0
