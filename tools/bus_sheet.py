"""Pictures of the buses (task 0888b), with the stage and the light of ``tools/van_sheet.py``.

    ~/venv/bin/python tools/bus_sheet.py city --shots corner,front --out /tmp/look --width 640 --samples 12       (a quick look)
    ~/venv/bin/python tools/bus_sheet.py city --size "l1 open=all" --cam "6.1,-3.9,1.6 0.6,0,1.35 50 .7" --out …   (from any place: at, aim, mm, height by width)
    … --grey  --stripes  --dusk  --level near  --keep /tmp/made  --colour "RAL 5015"

What ``--size`` takes: a length ("l1"), or any choice of the bus by its name ("doors=three", "open=front", "mirror=cameras", "open_motor=100", "sign=7_Hafen")."""
from __future__ import annotations

import math
import os
import sys
from dataclasses import replace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import van_sheet as S  # noqa: E402

# the camera's place, what it looks at, lens in mm, the picture's height by its width; x from the first axle, the doors on the right (-y)
SHOTS = {
    "corner": ((11.2, 6.4, 1.75), (-1.30, .25, 1.50), 40, .60), "doors": ((10.4, -7.6, 1.75), (-1.60, -.25, 1.50), 38, .60), "front": ((22.0, 0, 1.60), (0, 0, 1.62), 200, 1.18), "side": ((-3.35, 30.0, 1.6), (-3.35, 0, 1.55), 78, .36),
    "right": ((-3.35, -30.0, 1.6), (-3.35, 0, 1.55), 78, .36), "rear": ((-17.6, 6.8, 1.85), (-6.2, .2, 1.45), 42, .60), "back": ((-31.0, 0, 1.60), (-9, 0, 1.62), 200, 1.18), "screen": ((6.6, 2.7, 1.95), (2.35, .35, 1.75), 42, .72),
    "door": ((3.9, -4.3, 1.65), (1.45, -1.15, 1.42), 32, .98), "middle_door": ((-2.6, -5.2, 1.65), (-4.60, -1.2, 1.42), 36, .92), "lamp": ((5.0, 2.35, 1.10), (2.60, .90, .82), 55, .66), "tail": ((-12.4, 2.7, 1.35), (-9.40, .95, 1.02), 50, .80),
    "wheel": ((1.7, 4.4, 1.00), (-.10, 1.2, .72), 42, .70), "above": ((10.5, 7.5, 6.8), (-2.6, 0, 2.1), 38, .66), "window": ((1.6, 4.6, 1.95), (-1.4, 1.2, 1.90), 40, .66)}


def spec_of(kind, size="", **more):
    from fresing_render.core import vehicles as V
    for t in size.split():
        k, _, v = t.rpartition("=")
        more[k or "length"] = v.replace("_", " ") if k in ("sign", "number") else int(v) if k.startswith("open_") else v
    sp = V.new("bus", design="bus_" + kind, dirt=0.0, seed=3)
    return V.change(sp, **more) if more else sp


def made(kind, size, level, keep="", **more):
    """The bus as the app shows it; ``keep`` = a folder where each of its shapes stays until the code changes."""
    import glob
    import hashlib
    import pickle
    from fresing_render.core.vehicles import bus_frame as F, kit, modular
    sp = spec_of(kind, size, **more)
    lay = F.FRAME.layout(sp)
    h0 = b""
    if keep:
        os.makedirs(keep, exist_ok=True)
        h = hashlib.sha256()
        for f in sorted(glob.glob(os.path.join(ROOT, "fresing_render", "core", "vehicles", "**", "*.py"), recursive=True)):
            if os.path.basename(f) not in ("bus_space.py",):
                h.update(open(f, "rb").read())
        h0 = h.digest()
    shapes, parts, lamps, doors = {}, [], [], {}
    for p in lay.pieces():
        if p.kind == "hull":
            continue
        if p.key not in shapes:
            f = os.path.join(keep, hashlib.sha256(h0 + f"{level} {p.key}".encode()).hexdigest()[:20] + ".pickle") if keep else ""
            if f and os.path.isfile(f):
                with open(f, "rb") as q:
                    shapes[p.key] = pickle.load(q)
            else:
                shapes[p.key] = modular.model_of(p, level, False, F.BUDGET)
                if f:
                    with open(f, "wb") as q:
                        pickle.dump(shapes[p.key], q)
        m = modular.placed(shapes[p.key], p)
        new = modular.renamed([q.name for q in lamps], [q.name for q in m.lamps])
        for q in m.parts:
            a, _, b = q.lamp.rpartition(":")
            if a:
                q.lamp = f"{new.get(a, a)}:{b}"
        parts += m.parts
        lamps += [replace(q, name=new[q.name]) for q in m.lamps]
        doors.update(m.doors)
    return kit.Model(parts, None, lamps, lay.axle_list(), doors=doors)


def main(argv=None):
    S.SHOTS, S.spec_of, S.made = SHOTS, spec_of, made
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0].startswith("--"):
        argv.insert(0, "city")
    return S.main(argv)


if __name__ == "__main__":
    sys.exit(main())
