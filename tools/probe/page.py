import os, shutil, subprocess, sys, tempfile, time, pathlib, statistics
sys.path.insert(0, os.getcwd())
from fresing_render.core import web3d_env as env
B = env.find_browser(); url = pathlib.Path("/tmp/page.html").as_uri() + "?auto=0&frames=5"
QUIET = ["--disable-background-networking", "--disable-component-update", "--disable-sync", "--disable-default-apps", "--no-pings"]
print(B, os.path.realpath(B), subprocess.run([B, "--version"], capture_output=True, text=True).stdout.strip())
def one(extra):
    prof = tempfile.mkdtemp()
    a = [B, "--no-sandbox", "--headless=new", f"--user-data-dir={prof}", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
         "--ignore-gpu-blocklist", "--no-first-run", "--no-default-browser-check", "--disable-extensions", *extra,
         "--enable-logging=stderr", "--virtual-time-budget=20000", "--dump-dom", url]
    t = time.time()
    try:
        p = subprocess.run(a, capture_output=True, timeout=100)
        out, err = p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")
    except subprocess.TimeoutExpired as e:
        out, err = "", "TIMEOUT " + (e.stderr or b"").decode("utf-8", "replace")
    took = time.time() - t
    shutil.rmtree(prof, ignore_errors=True)
    import re
    m = re.search(r'data-fr-state="([^"]*)"', out); h = re.search(r'data-fr-held="([^"]*)"', out)
    return took, (m and m.group(1)), (h and h.group(1)), err, t
worst = (0, "")
res = {"as now": [], "quiet": []}
end = time.time() + float(sys.argv[1])
while time.time() < end:
    for k, x in (("as now", []), ("quiet", QUIET)):
        r = one(x); res[k].append(r[0]); print(k, round(r[0], 1), r[1], "held", r[2], flush=True)
        if r[0] > worst[0]: worst = (r[0], k, time.strftime("%H:%M:%S", time.gmtime(r[4])), r[3])
for k, v in res.items(): print("PROBE", k, "n", len(v), "median", round(statistics.median(v), 1), "min", round(min(v), 1), "max", round(max(v), 1))
print("WORST", worst[0], worst[1], "started", worst[2]); print(worst[3][:6000])
