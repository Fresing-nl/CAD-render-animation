import os, sys, time
sys.path.insert(0, os.getcwd())
from fresing_render.core import web3d_env as env
B = env.find_browser()
t = time.time(); w = env.wake(B)
print("PROBE start", round(w, 1), flush=True)
v = []
end = time.time() + float(sys.argv[1])
while time.time() < end:
    t = time.time(); g = env.read_page("/tmp/page.html", B, "auto=0&frames=5", 45)
    assert g["state"].startswith("ready") and g["tries"] == 1, g["state"]
    v.append(round(time.time() - t, 1))
print("PROBE pages", len(v), "first", v[0], "max", max(v))
