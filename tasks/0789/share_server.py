"""Tests and a render on one server: who is stopped when memory runs out, and who waits for the processor?
Needs root and the cgroup v1 folders of a Claude web machine; a real server says the same with systemd
(MemoryMax=, OOMPolicy=, CPUWeight=).
    python3 share_server.py memory
    python3 share_server.py cpu <blender>"""
import os, signal, subprocess, sys, time
MEM, CPU = "/sys/fs/cgroup/memory/fr0789", "/sys/fs/cgroup/cpu/fr0789"
GB = 1 << 30
HOLD = ("import time,sys\nb=[]\nfor i in range(int(sys.argv[1])):\n b.append(bytearray(b'x')*(64<<20)); time.sleep(float(sys.argv[2]))\n"
        "time.sleep(60)")
RENDER = """import bpy, time
s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 220
s.cycles.use_adaptive_sampling = False; s.render.resolution_x = 480; s.render.resolution_y = 270
s.render.filepath = '/tmp/fr0789_'
t = time.time(); bpy.ops.render.render(write_still=False); print('RENDER', round(time.time() - t, 1), flush=True)
"""


def put(p, name, v):
    with open(os.path.join(p, name), "w") as fh:
        fh.write(str(v))


def groups(top):
    out = {k: os.path.join(top, k) for k in ("render", "tests")}
    for p in out.values():
        os.makedirs(p, exist_ok=True)
    return out


def remove(top):
    for p in ("render", "tests", ""):
        os.rmdir(os.path.join(top, p) if p else top)


def start(group, *cmd, **kw):
    return subprocess.Popen(cmd, preexec_fn=lambda: put(group, "cgroup.procs", os.getpid()), **kw)


def stop(ps):
    for p in ps:
        p.poll() is None and p.send_signal(signal.SIGKILL)
        p.wait()
    time.sleep(0.5)


def memory(name, limits):
    """"The machine" is a group of 5 GB. The render holds 2.5 GB; 6 tests grow to 1 GB each."""
    os.makedirs(MEM, exist_ok=True)
    put(MEM, "memory.limit_in_bytes", 5 * GB)
    g = groups(MEM)
    if limits:
        put(g["tests"], "memory.limit_in_bytes", 2 * GB)
    render = start(g["render"], sys.executable, "-c", HOLD, "40", "0.01")
    time.sleep(4)
    tests = [start(g["tests"], sys.executable, "-c", HOLD, "16", "0.15") for _ in range(6)]
    time.sleep(10)
    print(f"{name}: the render is {'running' if render.poll() is None else 'KILLED'}; tests killed "
          f"{sum(p.poll() is not None for p in tests)} of 6", flush=True)
    stop([render, *tests])
    remove(MEM)


def cpu(name, blender, tests, weights):
    os.makedirs(CPU, exist_ok=True)
    g = groups(CPU)
    if weights:
        put(g["render"], "cpu.shares", 10240)
        put(g["tests"], "cpu.shares", 102)
    busy = [start(g["tests"], sys.executable, "-c", "while 1: pass") for _ in range(tests)]
    r = start(g["render"], blender, "--background", "--factory-startup", "--python-expr", RENDER, stdout=subprocess.PIPE, text=True)
    out = r.communicate()[0]
    print(name, [l for l in out.splitlines() if l.startswith("RENDER")], flush=True)
    stop(busy)
    remove(CPU)


if sys.argv[1] == "memory":
    memory("No limits", False)
    memory("Tests at most 2 GB", True)
else:
    b = sys.argv[2]
    cpu("Render alone", b, 0, False)
    cpu("With 8 busy tests, no rule", b, 8, False)
    cpu("With 8 busy tests, the render first", b, 8, True)
