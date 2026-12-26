"""Pictures of the walking excavator put together from modules (task 0908b), in the yard of ``tools/machine_sheet.py``: ``excavator_sheet.py`` with its own places.

    ~/venv/bin/python tools/walker_sheet.py --shots corner,side --out /tmp/look --width 1000 --samples 10
    ~/venv/bin/python tools/walker_sheet.py --only leg,wheel,ram,line --shots leg --out /tmp/look             (some pieces only)
"""
from __future__ import annotations

import sys

import excavator_sheet as E

# standing as it drives, digging before itself, a leg up on a bank, stretched out
WIDE = {f"side_{i}": 25 for i in ("fl", "fr", "rl", "rr")} | {f"turn_{i}": a for i, a in (("fl", -25), ("fr", 25), ("rl", 25), ("rr", -25))}
WIDE = {k: (v if k.startswith("side") else 0) for k, v in WIDE.items()}
E.POSES = {"rest": {}, "dig": {"raise": 30, "stick": -105, "curl": -45, "out": .5}, "reach": {"raise": 22, "stick": -62, "curl": -40, "out": 1.0}, "wide": {**WIDE, "raise": 34, "stick": -112, "curl": -45, "out": .5}}
# a shot: the camera's place, what it looks at, lens in mm, picture's height by its width, the pose
E.SHOTS = {
    "corner": ((6.6, 7.0, 1.85), (-1.35, .15, 1.75), 34, .72, "dig"), "side": ((-1.15, 30.0, 1.7), (-1.15, 0, 1.95), 96, .56, "dig"), "rear": ((-11.4, 6.4, 2.2), (-2.55, 0, 1.45), 42, .72, "dig"), "right": ((-1.15, -30.0, 1.7), (-1.15, 0, 1.95), 96, .56, "dig"),
    "front": ((19, 0, 1.7), (0, 0, 1.75), 105, 1.0, "dig"), "back": ((-24, 0, 1.7), (-2, 0, 1.55), 130, 1.0, "dig"), "above": ((3.4, 5.2, 5.6), (-2.3, .05, 1.35), 38, .80, "dig"), "wide": ((6.6, 7.4, 2.4), (-1.5, .15, 1.55), 32, .72, "wide"),
    "leg": ((1.0, 2.9, 1.75), (-1.0, .55, .80), 38, .75, "dig"), "leg_in": ((.9, -.55, 1.55), (-.9, .55, .80), 30, .80, "dig"), "wheel": ((1.55, 2.75, .95), (.05, 1.05, .66), 48, .85, "dig"), "tyre": ((2.6, 1.5, .9), (.05, .95, .66), 55, .85, "dig"),
    "foot": ((1.5, .25, .75), (-.15, .25, .50), 40, 1.0, "dig"), "frame": ((-2.6, 3.1, .95), (-2.6, .4, .85), 30, .66, "dig"), "under": ((1.8, .4, .55), (-2.0, 0, .85), 34, .66, "dig"), "cab": ((-.45, 3.9, 2.35), (-2.15, .75, 1.95), 38, .84, "dig"),
    "inside": ((-.3, 1.9, 2.35), (-2.0, .7, 1.85), 40, .84, "dig"), "bucket": ((4.7, 2.6, 1.5), (2.4, -.15, .95), 45, .80, "dig"), "joint": ((3.9, 3.4, 3.4), (1.3, -.2, 2.9), 45, .80, "dig"), "boom": ((.9, 3.2, 3.1), (-.6, -.2, 2.35), 36, .75, "dig"),
    "engine": ((-6.3, 2.9, 3.3), (-3.3, 0, 1.75), 40, .72, "dig"), "tail": ((-7.4, -3.4, 1.9), (-3.4, -.1, 1.45), 40, .72, "dig"), "tank": ((-.6, -3.9, 2.3), (-2.4, -.8, 1.6), 36, .75, "dig"),
    "reach": ((8.5, 13.0, 2.2), (1.3, 0, 1.85), 40, .55, "reach")}


if __name__ == "__main__":
    argv = sys.argv[1:]
    sys.exit(E.main(argv if "--kind" in argv else ["--kind", "walker", *argv]))
