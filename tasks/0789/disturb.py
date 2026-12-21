"""What happens when something goes wrong half-way (real Blenders, the public test crane, 8 frames of 240 x 136):
    python disturb.py <finished queue folder> <work folder> <server.json> <start-server command> [names]
Every case ends with the pictures of a film nothing disturbed."""
import glob, hashlib, json, os, re, shutil, signal, subprocess, sys, time

src, work, conf, serve = sys.argv[1:5]
only = sys.argv[5:]
HERE = os.path.dirname(os.path.abspath(__file__))
SENDER = os.path.join(HERE, "..", "..", "fresing_render", "server", "sender.py")
STORE = "/srv/fr/store"


def queue(name, out=None):
    q = os.path.join(work, "q_" + name)
    os.makedirs(q)
    d = json.load(open(os.path.join(src, "queue.json")))
    out = out or os.path.join(work, "out_" + name.split("+")[0])
    j = next(dict(j) for j in d["jobs"] if j["kind"] == "ANIMATION")
    j.update(piece=[1, 8], out_dir=out, scale=0.25)
    d["jobs"] = [j]
    json.dump(d, open(os.path.join(q, "queue.json"), "w"))
    return q, out


def send(q):
    return subprocess.Popen([sys.executable, SENDER, q, conf], stdout=open(os.path.join(q, "log.txt"), "a"), stderr=subprocess.STDOUT)


def frames(out):
    return sorted(glob.glob(os.path.join(out, "*", "frame_????.png")))


def until(what, most=100):
    t0 = time.time()
    while not what():
        if time.time() - t0 > most:
            raise SystemExit("waited too long")
        time.sleep(0.1)


def end(q):
    st = json.load(open(os.path.join(q, "status.json")))
    return [(j["status"], j["message"]) for j in st["jobs"].values()]


def rendered():
    """Frames the server's logs of all runs name (saved before the run is taken off)."""
    n = 0
    for p in glob.glob(STORE + "/users/*/runs/*/log_*.txt"):
        n = n + len(re.findall(r"^frame \d+: render", open(p, errors="replace").read(), re.M))
    return n


def blenders():
    r = subprocess.run(["pgrep", "-f", "card.py -- " + STORE], capture_output=True, text=True).stdout.split()
    return [int(x) for x in r]


def server(on):
    if on:
        subprocess.run(serve, shell=True)
    else:
        for p in subprocess.run(["pgrep", "-f", "program/receiver.py"], capture_output=True, text=True).stdout.split():
            os.kill(int(p), signal.SIGKILL)


def watch(p):
    top = 0
    while p.poll() is None:
        top = max(top, rendered())
        time.sleep(0.1)
    return top


def case(name, f):
    if only and name not in only:
        return
    t0 = time.time()
    print(f"\n== {name}", flush=True)
    f()
    print(f"   ({time.time() - t0:.0f} s)", flush=True)


def undisturbed():
    q, out = queue("plain")
    n = watch(send(q))
    print("  ", len(frames(out)), "frames back,", n, "rendered;", end(q))


def stop_and_go():
    q, out = queue("stop")
    p = send(q)
    until(lambda: len(frames(out)) >= 2)
    open(os.path.join(q, "stop"), "w").close()
    p.wait()
    k = len(frames(out))
    print("   stopped:", k, "frames here;", end(q), "; runs left on the server:", len(glob.glob(STORE + "/users/*/runs/*")))
    q2, _ = queue("stop+2", out)
    n = watch(send(q2))
    print("   started again:", len(frames(out)), "frames here,", n, "rendered;", end(q2))


def server_off():
    q, out = queue("off")
    p = send(q)
    until(lambda: len(frames(out)) >= 3)
    server(False)
    t = time.time()
    time.sleep(5)
    print("   server killed with", len(frames(out)), "frames here; the panel says:", end(q), "; its Blenders left:", len(blenders()))
    server(True)
    n = watch(p)
    print("   server on again:", len(frames(out)), "frames here,", n, "rendered in all;", end(q))


def lost_card():
    q, out = queue("card")
    p = send(q)
    until(lambda: len(frames(out)) >= 2)
    os.kill(blenders()[0], signal.SIGKILL)
    n = watch(p)
    print("   one card's Blender killed:", len(frames(out)), "frames here,", n, "rendered;", end(q))


def pc_off():
    q, out = queue("pc")
    p = send(q)
    until(lambda: len(frames(out)) >= 2)
    p.kill()
    p.wait()
    k = len(frames(out))
    until(lambda: glob.glob(STORE + "/users/*/runs/*/over.json"))
    print("   this PC off with", k, "frames here; the server finished alone")
    send(q).wait()
    print("   this PC on again:", len(frames(out)), "frames here;", end(q), glob.glob(out + "/*.mp4"))


for f in (undisturbed, stop_and_go, server_off, lost_card, pc_off):
    case(f.__name__, f)
sums = {}
for out in sorted(glob.glob(os.path.join(work, "out_*"))):
    fs = [p for p in frames(out)]
    sums[os.path.basename(out)] = len(fs)
print("\nframes per case:", sums)
