"""What the cabs looked like before "Full" came (task 1017a): a print of every kind and size at each level, in ``data/cab_prints_1017a.json``.

A print is, per name of a part: how many pieces, how many triangles, and the sums of its points, rounded: a point that moves shows.
They hold for one ``bake.CODE`` ("code" in the file): who changes a shape on purpose raises that number, and the prints then wait to be taken again – do it
before the next work on a cab: ``~/venv/bin/python tests/cab_prints.py --record`` (all kinds, about ten minutes).
"""
import json
import os
import subprocess
import sys

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "cab_prints_1017a.json")
# numpy's way for processors with AVX-512 gives other last digits, and a thinned shape then loses other triangles (seen on GitHub: some machines have it, some not).
# BLAS dispatches separately. Use the same single AVX2 kernel before Python starts, including when
# recording. The older truck integration prints were taken with Nehalem and keep their own override.
PLAIN = {"NPY_DISABLE_CPU_FEATURES": "X86_V4 AVX512_ICL AVX512_SPR",
         "OPENBLAS_NUM_THREADS": "1", "OPENBLAS_CORETYPE": "Haswell"}
LEVELS = ("close", "near", "light", "distant")


def prints(m) -> dict:
    import numpy as np
    out: dict = {}
    for p in m.parts:
        if len(p.V):
            a = out.setdefault(p.name, [0, 0, np.zeros(3)])
            a[0], a[1], a[2] = a[0] + 1, a[1] + len(p.T), a[2] + np.abs(p.V[p.T]).sum((0, 1))
    return {n: [k, t, [round(float(c), 1) for c in s]] for n, (k, t, s) in sorted(out.items())}


def stored() -> dict:
    """The prints, {} when the shapes were changed on purpose since."""
    from fresing_render.core.vehicles import bake
    with open(FILE, encoding="utf-8") as f:
        was = json.load(f)
    return was if was.pop("code") == str(bake.CODE) else {}


def of(kind, size, level) -> dict:
    from fresing_render.core.vehicles import cab_kit
    return prints(cab_kit.cab(kind, size, level))


def now(kind: str, sizes=(), levels=LEVELS) -> dict:
    """{"kind/size/level": print} of the code as it is, by a program of its own (``PLAIN`` holds only from numpy's start)."""
    r = subprocess.run([sys.executable, os.path.abspath(__file__), "--now", kind, ",".join(sizes), ",".join(levels)], env={**os.environ, **PLAIN}, capture_output=True, text=True, timeout=900)
    if r.returncode:
        raise RuntimeError(r.stderr[-2000:])
    return json.loads(r.stdout.rpartition("PRINTS ")[2])


def differs(a: dict, b: dict) -> list:
    """What is not the same, in words. (A sum may be off by a hair: another machine's last digit.)"""
    out = [f"{n}: only {'before' if n in a else 'now'}" for n in sorted(set(a) ^ set(b))]
    for n in sorted(set(a) & set(b)):
        (k, t, s), (k2, t2, s2) = a[n], b[n]
        if (k, t) != (k2, t2) or max(abs(p - q) for p, q in zip(s, s2)) > .2 + 2e-4 * max(s):
            out.append(f"{n}: {k} pieces, {t} triangles, {s} -> {k2}, {t2}, {s2}")
    return out


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import bpy                                                       # noqa: F401 (it brings Fresing Render's libraries)
    from fresing_render.core.vehicles import cab_kit
    if "--now" in sys.argv:
        kind, sizes, levels = sys.argv[2:5]
        print("PRINTS " + json.dumps({f"{kind}/{s.id}/{q}": of(kind, s.id, q) for s in cab_kit.cabs()[kind].sizes if not sizes or s.id in sizes.split(",") for q in levels.split(",")}))
    elif "--record" in sys.argv:
        from concurrent.futures import ThreadPoolExecutor
        from fresing_render.core.vehicles import bake
        have = stored()
        with ThreadPoolExecutor(3) as pool:
            for got in pool.map(now, [a for a in sys.argv[1:] if not a.startswith("-")] or list(cab_kit.cabs())):
                have.update(got)
        have["code"] = str(bake.CODE)
        with open(FILE, "w", encoding="utf-8") as f:
            f.write("{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps(v, separators=(',', ':'))}" for k, v in sorted(have.items())) + "\n}\n")
