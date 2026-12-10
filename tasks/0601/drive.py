"""Outside Blender: start Xvfb + Blender, send commands, real pointer events (XTEST), screenshots."""
import os, subprocess, sys, time, glob
S = os.environ.get("PROTO0601", "/tmp/proto0601")      # a scratch folder: cmd/, shots/, fr_user/ (web_install_app.py --user), proto/ = these scripts
CMD = S + "/cmd"; DISP = ":93"
os.environ["DISPLAY"] = DISP
BL = os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender")

def start(w=2560, h=1440, extra_env=None, simulate=False):
    for f in glob.glob(CMD + "/*"): os.remove(f)
    subprocess.Popen(["Xvfb", DISP, "-screen", "0", f"{w}x{h}x24", "-nolisten", "tcp"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    time.sleep(1.5)
    env = dict(os.environ, DISPLAY=DISP, BLENDER_USER_RESOURCES=S + "/fr_user", PROTO_CMD=CMD, FRESING_NO_WELCOME="1",
               FRESING_WORKSPACE_START="All functions", FRESING_NO_USAGE="1", **(extra_env or {}))
    log = open(S + "/blender.log", "w")
    p = subprocess.Popen([BL, "-p", "0", "0", str(w), str(h), "--app-template", "fresing_render", *(["--enable-event-simulate"] if simulate else []),
                          "--python", S + "/proto/server.py"], env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    open(S + "/pids", "w").write(str(p.pid))
    for _ in range(300):
        if os.path.exists(CMD + "/ready"): return True
        time.sleep(0.2)
    return False

_n = [int(time.time() * 10) % 100000000]
def bl(code, wait=120):
    _n[0] += 1
    p = f"{CMD}/{_n[0]:010d}.py"
    open(p + ".tmp", "w").write(code); os.rename(p + ".tmp", p)
    out = p[:-3] + ".out"
    t = time.time()
    while time.time() - t < wait:
        if os.path.exists(out):
            time.sleep(0.02)
            return open(out).read()
        time.sleep(0.03)
    return "TIMEOUT"

_d = [None]
def dpy():
    if _d[0] is None:
        from Xlib import display
        _d[0] = display.Display(DISP)
    return _d[0]
def move(x, y):
    from Xlib import X; from Xlib.ext import xtest
    xtest.fake_input(dpy(), X.MotionNotify, x=int(x), y=int(y)); dpy().sync()
def press(b=1):
    from Xlib import X; from Xlib.ext import xtest
    xtest.fake_input(dpy(), X.ButtonPress, b); dpy().sync()
def release(b=1):
    from Xlib import X; from Xlib.ext import xtest
    xtest.fake_input(dpy(), X.ButtonRelease, b); dpy().sync()
def key(name, down=True):
    from Xlib import X, XK; from Xlib.ext import xtest
    kc = dpy().keysym_to_keycode(XK.string_to_keysym(name))
    xtest.fake_input(dpy(), X.KeyPress if down else X.KeyRelease, kc); dpy().sync()
def glide(x0, y0, x1, y1, n=20, dt=0.02):
    for i in range(1, n + 1):
        move(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n); time.sleep(dt)
def shot(name, crop=None):
    full = f"{S}/shots/{name}.png"
    subprocess.run(["import", "-window", "root", full], check=False)
    if crop:
        x, y, w, h = crop
        subprocess.run(["convert", full, "-crop", f"{w}x{h}+{x}+{y}", "+repage", full], check=False)
    return full
def stop():
    subprocess.run("pkill -f 'Xvfb :93'; pkill -f proto/server.py", shell=True)

CR="/home/user/CAD-render-animation/tests/data/test_crane_a.step"
def crane(until=8):
    print(bl(f"""
with override():
    result = bpy.ops.fresing.import_step(filepath={CR!r}, quality="draft")
"""))
    for i in range(80):
        r=bl('result=bpy.context.scene.fresing.model_count')
        if r.strip() not in ("0","None"): break
        time.sleep(0.5)
    return bl(f"""
sc=bpy.context.scene
mod("blender.lesson").run(sc,"crane",until={until})
A=mod("blender.animation"); a=A.active(sc)
result=(a.name,[(b.kind,b.start,b.duration) for b in a.blocks])
""")
