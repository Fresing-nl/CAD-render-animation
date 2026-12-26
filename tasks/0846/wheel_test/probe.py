"""First half of the wheel test: every way tried in a program of its own, so that one that crashes stops nothing.

    python probe.py <results folder>           all ways, writes "Wheel result.txt" and ways.json
    python probe.py --one <key>                 one way (called by the line above)
"""
import json
import os
import platform
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ways  # noqa: E402

VERSION = "1"


def one(key: str) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    w = next(c for c in ways.ALL if c.key == key)()
    t = time.perf_counter()
    try:
        w.open()
        opened = time.perf_counter() - t
        while time.perf_counter() - t < 4.0:                    # some lists fill in only after a moment
            got = w.read()
            time.sleep(0.02)
        if not w.names:
            w.scan()
    except ways.No as why:
        print(f"  does not work here: {why}")
        sys.exit(3)
    print(f"  opened in {1000 * opened:.0f} ms, devices: {', '.join(w.names) or 'none'}")
    for line in w.about:
        print(line)
    print("  first numbers: " + (", ".join(f"{k} = {v}" for k, v in got.items() if "button" not in k and "bit" not in k) or "none"))
    sys.stdout.flush()
    os._exit(0)                                                  # no tidying up: a fault there would hide a good answer


def main(folder: str) -> None:
    os.makedirs(folder, exist_ok=True)
    good = []
    with open(os.path.join(folder, "Wheel result.txt"), "w", encoding="utf-8") as f:
        def say(text=""):
            print(text)
            f.write(text + "\n")
            f.flush()
        say(f"Fresing wheel test {VERSION} (task 0846f), {time.strftime('%d %b %Y %H:%M')}")
        say(f"Windows {platform.version()}, Python {platform.python_version()}")
        say("\n=== Programs that may stand between the wheel and an app")
        for line in ways.running():
            say(line)
        say("\n=== What Windows shows (names and USB numbers)")
        for line in ways.plugged_in():
            say(line)
        for c in ways.ALL:
            say(f"\n=== First look: {c.title}")
            try:
                r = subprocess.run([sys.executable, os.path.abspath(__file__), "--one", c.key], capture_output=True, timeout=40,
                                   creationflags=ways.NO_WINDOW)
            except subprocess.TimeoutExpired:
                say("  gave no answer in 40 s: left out")
                continue
            for line in r.stdout.decode("utf-8", "replace").splitlines():
                say(line)
            if r.returncode == 0:
                good.append(c.key)
            elif r.returncode != 3:
                say(f"  STOPPED with code 0x{r.returncode & 0xFFFFFFFF:08X}: left out")
                for line in r.stderr.decode("utf-8", "replace").splitlines()[-6:]:
                    say("    " + line.replace(HERE, "."))
    with open(os.path.join(folder, "ways.json"), "w", encoding="utf-8") as f:
        json.dump(good, f)


if __name__ == "__main__":
    one(sys.argv[2]) if sys.argv[1] == "--one" else main(sys.argv[1])
