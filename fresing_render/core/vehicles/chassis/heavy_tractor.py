"""The tractor in front of a wind turbine's parts (task 0884n): four axles, a steered one that lifts ahead of the two driven ones.

Sizes after the 6 x 2 with a lifting axle and the 6 x 4 of ``axle_sets.py``; built for 9 t in front, 7.5 + 2 x 13 t behind (a heavy-haul tractor's plate; estimated).
"""
from __future__ import annotations

from ..truck_frame import Axles
from .axle_sets import TAG, D

MODULE = Axles("8x4_tractor", "8 x 4, for heavy trailers", weight=.3, rear=((-TAG, False, True, False, True), D, (TAG, True, False, True, False)), wheelbase=(4.4, 5.6), tractor=(4.4, 4.7), overhang=(.825, .85, 3.0), kerb=(4.95, 5.05), rated=42.0,
               source="estimated: fm62tp3a's lifting axle ahead of fm64t3a's two driven ones")
