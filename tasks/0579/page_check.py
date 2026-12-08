"""Task 0579: the pick page checked headless (the pre-installed Chromium through Node's Playwright) at 1280 and 390 px:
no script errors, the page's play rule gives the prototype's frames (screen_core.video_frame_at) for 200 random plans,
the mock-up's screen shows the right state, the Copy line has every pick, the page fits the phone width.
Run from the repository root: ``~/venv/bin/python tasks/0579/page_check.py [--shots <folder>]``."""
import json
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import screen_core as S  # noqa: E402


def plans():
    rnd = random.Random(11)
    out = []
    for _ in range(200):
        vf = rnd.choice([24, 25, 30, 50, 60])
        ev, t = [], 0.0
        for _k in range(rnd.randint(1, 6)):
            t += rnd.uniform(0.04, 3)
            what = rnd.choice(["play", "pause", "go_on", "standby", "off", "play"])
            ev.append({"at": round(t, 2), "what": what,
                       "video_at": round(rnd.uniform(0, 8), 2) if what == "play" and rnd.random() < .6 else None})
        p = {"film_fps": 25, "video_fps": vf, "video_frames": int(10 * vf), "first_frame": 1,
             "loop": rnd.random() < .3, "events": ev}
        sp = S.Plan(25, vf, int(10 * vf), 300, loop=p["loop"],
                    events=[S.Event(e["at"], e["what"], e["video_at"]) for e in ev])
        p["want"] = [list(S.video_frame_at(sp, f)) for f in range(1, 301)]
        out.append(p)
    return out


def main():
    shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else ""
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(plans(), f)
    page = os.path.join(os.path.dirname(HERE), "0579_page", "index.html")
    env = dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip())
    r = subprocess.run(["node", os.path.join(HERE, "page_check.js"), page, f.name, shots], env=env,
                       capture_output=True, text=True)
    os.unlink(f.name)
    print(r.stdout, r.stderr)
    if r.returncode == 0:
        open(os.path.join(HERE, "page_check.json"), "w").write(r.stdout.strip().splitlines()[-1] + "\n")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
