"""Check the Linux web setup with one fresh Blender window under Xvfb."""
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SETUP = dict(re.findall(r'^([A-Z_]+_VERSION)="([^"]+)"', Path(__file__).with_name("web_setup.sh").read_text(), re.M))
VERSION = SETUP["BLENDER_VERSION"]

# Executed by the actual Blender binary. A zero exit alone can also mean the script never ran.
SMOKE = """
import bpy, sys
print("Blender", bpy.app.version_string, bpy.app.binary_path, flush=True)
if bpy.app.version != tuple(map(int, sys.argv[-1].split("."))) or bpy.app.background:
    raise RuntimeError("Expected a Blender " + sys.argv[-1] + " window")
sys.path.insert(0, sys.argv[-2])
import fresing_render
fresing_render.register()
settings = bpy.context.scene.fresing
settings.import_quality = "fine"
if settings.import_quality != "fine":
    raise RuntimeError("The app did not keep the import quality")
fresing_render.unregister()
print("Fresing Render registration and import setting passed", flush=True)
bpy.ops.wm.quit_blender()
"""


def free_memory():
    info = Path("/proc/meminfo").read_text()
    available = int(re.search(r"MemAvailable:\s+(\d+)", info)[1]) * 1024
    group = Path("/sys/fs/cgroup")
    limit = group / "memory.max"
    if limit.exists() and limit.read_text().strip().isdigit():
        available = min(available, int(limit.read_text()) - int((group / "memory.current").read_text()))
    return available


def check():
    home = Path.home()
    blender = home / f"blender-{VERSION}/blender-{VERSION}-linux-x64/blender"
    python = home / "venv/bin/python"
    wheels = home / "linux-wheels"
    print(f"Python {sys.version.split()[0]} at {sys.executable}")
    print(f"Free memory {free_memory()/1e9:.2f} GB, disk {shutil.disk_usage(ROOT).free/1e9:.2f} GB at {ROOT}")
    missing = []
    for path in (python, blender):
        print(path)
        if not path.is_file() or not os.access(path, os.X_OK):
            missing.append(str(path))
    if python.is_file() and os.access(python, os.X_OK):
        subprocess.run([python, "--version"], check=True, timeout=5)
    for name in ("Xvfb", "xvfb-run", "xauth", "import", "convert"):
        path = shutil.which(name)
        print(name, path or "missing")
        if not path:
            missing.append(name)
    for name, key in (("cadquery_ocp_novtk", "OCP"), ("cadquery_ocp_proxy", "OCP"),
                      ("manifold3d", "MANIFOLD"), ("pypdfium2", "PDFIUM")):
        prefix = name + "-" + SETUP[key + "_VERSION"]
        wheel = next(wheels.glob(prefix + "-*.whl"), None)
        print(wheel or wheels / prefix)
        if not wheel:
            missing.append(prefix)
    if missing:
        return "Missing " + ", ".join(missing)
    with tempfile.TemporaryDirectory() as tmp:
        cmd = ["xvfb-run", "-a", str(blender), "--factory-startup", "--python-exit-code", "1",
               "--python-expr", SMOKE, "--", str(ROOT), VERSION]
        with subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              env=dict(os.environ, BLENDER_USER_RESOURCES=tmp), text=True, errors="replace") as proc:
            try:
                output, _ = proc.communicate(timeout=100)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                return "Blender window test timed out"
        print(output.rstrip())
        if proc.returncode or "Fresing Render registration and import setting passed" not in output.splitlines():
            return f"Blender {VERSION} window test failed"


if __name__ == "__main__":
    try:
        error = check()
    except (OSError, subprocess.SubprocessError) as exc:
        error = str(exc)
    print(error or "READY")
    sys.exit(1 if error else 0)
