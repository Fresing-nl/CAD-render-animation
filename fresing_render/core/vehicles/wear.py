"""How worn and how dirty a machine is: six numbers, 0 – 1 (the rule of task 0921; plain Python). ``blender/machine_wear.py`` draws them.

**At 0 it is brand new:** nothing of it is drawn, and a render costs nothing extra. The shape says *where* it wears (the looks "bodywear" and "ironwear": what digs,
slides or is walked on; edges go first by themselves), the numbers say *how much*. This file is the one place where names and ready sets stand: names and values are those of
``tasks/0921/WEAR-API.md``, whose sliders take it over (0921b).
"""
from __future__ import annotations

NAMES = ("paint", "rust", "fade", "dirt", "dust", "grease")          # paint worn off, rust, faded, dirt and mud, dust, grease
READY = {"new": (0, 0, 0, 0, 0, 0), "nearly": (.10, 0, 0, .10, .12, .10), "used": (.42, .32, .32, .60, .50, .55), "worn": (.80, .80, .80, .80, .80, .80)}


def numbers(how="nearly") -> dict:
    """{property: value} an object carries; ``how`` = a ready set's name or six numbers."""
    v = READY[how] if isinstance(how, str) else how
    return {"fr_w_" + n: float(max(0.0, min(1.0, q))) for n, q in zip(NAMES, v, strict=True)}
