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
    "wheel": ((1.7, 4.4, 1.00), (-.10, 1.2, .72), 42, .70), "above": ((10.5, 7.5, 6.8), (-2.6, 0, 2.1), 38, .66), "window": ((1.6, 4.6, 1.95), (-1.4, 1.2, 1.90), 40, .66),
    "motor": ((-13.2, 2.4, 1.35), (-9.40, .05, .98), 48, .70), "nose": ((5.6, 1.7, 1.55), (2.55, .10, 1.05), 48, .72), "mirror": ((5.0, 3.6, 2.35), (2.45, 1.10, 2.25), 48, .76)}

# a coach is higher, 12.3 m long; what is not here is taken from above
COACH = {
    "corner": ((11.6, 7.3, 1.80), (-1.20, .20, 1.72), 40, .60), "doors": ((11.0, -8.0, 1.85), (-1.50, -.20, 1.72), 40, .60), "front": ((22.0, 0, 1.80), (0, 0, 1.86), 178, 1.18), "side": ((-3.31, 30.0, 1.8), (-3.31, 0, 1.78), 78, .36),
    "right": ((-3.31, -30.0, 1.8), (-3.31, 0, 1.78), 78, .36), "rear": ((-17.8, 7.2, 2.00), (-6.4, .2, 1.72), 42, .60), "back": ((-31.0, 0, 1.80), (-9, 0, 1.86), 178, 1.18), "screen": ((6.4, 3.0, 2.10), (2.30, .30, 1.95), 38, .80),
    "door": ((4.2, -4.4, 1.75), (1.75, -1.15, 1.72), 30, 1.10), "lamp": ((5.0, 2.45, 1.15), (2.60, .90, .86), 55, .66), "tail": ((-12.9, 3.0, 1.55), (-9.50, .85, 1.25), 46, .84), "mirror": ((5.0, 3.6, 2.45), (2.55, 1.15, 2.62), 48, .76),
    "motor": ((-13.6, 2.3, 1.55), (-9.40, .05, 1.22), 48, .70), "hold": ((-.3, 5.4, 1.45), (-2.9, .9, .98), 34, .66), "above": ((10.5, 8.0, 7.4), (-2.8, 0, 2.5), 38, .66), "nose": ((5.6, 1.7, 1.75), (2.55, .10, 1.10), 48, .72)}

# two decks: 4.0 to 4.3 m high, 13 to 14 m long
DOUBLE = {
    "corner": ((13.4, 8.6, 1.80), (-2.60, .20, 1.98), 60, .56), "doors": ((13.0, -9.2, 1.85), (-2.70, -.20, 1.98), 60, .56), "front": ((26.0, 0, 2.10), (0, 0, 2.10), 176, 1.40), "side": ((-3.95, 34.0, 2.1), (-3.95, 0, 2.08), 78, .38),
    "right": ((-3.95, -34.0, 2.1), (-3.95, 0, 2.08), 78, .38), "rear": ((-20.6, 8.6, 2.00), (-6.6, .2, 1.98), 60, .56), "back": ((-36.0, 0, 2.10), (-9, 0, 2.10), 176, 1.40), "screen": ((7.4, 3.6, 2.60), (2.30, .30, 2.55), 38, .90),
    "door": ((4.0, -4.6, 1.75), (1.55, -1.15, 1.55), 30, 1.00), "lamp": ((5.0, 2.45, 1.15), (2.60, .90, .86), 55, .66), "tail": ((-14.6, 3.2, 1.55), (-11.00, .85, 1.25), 46, .84), "mirror": ((5.4, 3.9, 2.45), (2.55, 1.15, 2.25), 48, .76),
    "motor": ((-15.4, 2.4, 1.55), (-11.0, .05, 1.22), 48, .70), "above": ((12.5, 9.5, 8.4), (-3.2, 0, 2.7), 38, .66), "nose": ((5.6, 1.7, 1.75), (2.55, .10, 1.05), 48, .72), "stairs": ((1.2, 6.2, 2.30), (-1.6, .9, 2.15), 40, .74),
    "wheel": ((1.7, 4.4, 1.00), (-.10, 1.2, .72), 42, .70), "window": ((-1.6, 5.4, 2.6), (-4.2, 1.2, 2.45), 40, .66)}
# the old ones: square, 3.0 to 3.3 m high
OLD = {"corner": ((10.9, 6.6, 1.70), (-1.20, .20, 1.52), 41, .60), "doors": ((10.4, -7.4, 1.70), (-1.40, -.20, 1.52), 40, .60), "rivets": ((-1.0, 3.6, 1.55), (-2.6, 1.2, 1.35), 42, .70)}


def spec_of(kind, size="", **more):
    from fresing_render.core import vehicles as V
    for t in size.split():
        k, _, v = t.rpartition("=")
        more[k or "length"] = v.replace("_", " ") if k in ("sign", "number") else v.split(",") if k in ("at_rear", "at_side", "on_roof", "inside") else int(v) if k.startswith("open_") else v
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
                    new = f"{f}.{os.getpid()}"                         # (two pictures made side by side share the folder)
                    with open(new, "wb") as q:
                        pickle.dump(shapes[p.key], q)
                    os.replace(new, f)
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
    S.shots = lambda kind: {**SHOTS, **(COACH if kind == "coach" else DOUBLE if kind.startswith("double") else {**COACH, **OLD} if kind == "old_coach" else OLD if kind == "old_city" else {})}
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0].startswith("--"):
        argv.insert(0, "city")
    return S.main(argv)


if __name__ == "__main__":
    sys.exit(main())
