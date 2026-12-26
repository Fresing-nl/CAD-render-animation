"""How worn and how dirty a machine is: six numbers, 0 – 1 (the rule of task 0921; plain Python). ``blender/machine_wear.py`` draws them.

**At 0 it is brand new:** nothing of it is drawn, and a render costs nothing extra. The shape says *where* it wears (the looks "bodywear" and "ironwear": what digs,
slides or is walked on; edges go first by themselves), the numbers say *how much*. This file is the one place where names and ready sets stand: 0921's sliders take it over.
"""
from __future__ import annotations

NAMES = ("paint", "rust", "faded", "dirt", "dust", "grease")          # paint worn off, rust, faded, dirt and mud, dust, grease
READY = {"new": (0, 0, 0, 0, 0, 0), "nearly": (.10, 0, 0, .10, .12, .10), "used": (.50, .22, .20, .42, .38, .40), "worn": (.85, .62, .60, .70, .60, .70)}


def numbers(how="nearly") -> dict:
    """{property: value} an object carries; ``how`` = a ready set's name or six numbers."""
    v = READY[how] if isinstance(how, str) else how
    return {"fr_w_" + n: float(max(0.0, min(1.0, q))) for n, q in zip(NAMES, v, strict=True)}
