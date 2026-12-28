"""Six axles for the longest concrete pumps (task 0894h). Sources, 28 Dec 2026: the makers' sheets of pumps from 58 to 62 m say "6 axles" and give the gross weight (54 – 62 t) and the whole
length (14.3 – 16 m); the distances are those of ``axle_sets`` (1.37 m between rear axles, 1.995 m between the steered ones). Its own weight is worked out: the 10 x 4 of ``axle_sets`` and one steered axle
of 1.0 t more. Weight 0: nobody gets it by chance."""
from __future__ import annotations

from ..truck_frame import Axles

MODULE = Axles("12x4", "12 x 4", weight=0, front=(0.0, -1.995), rear=((1.37, False, True, False, True), (0.0, True, False, True, False), (-1.37, True, False, True, False), (-2.74, False, True, False, True)),
               wheelbase=(5.6, 7.9), overhang=(.845, .62, 2.7), kerb=(7.2, 6.2), rated=60.0, source="the pump makers' sheets (task 0894h)")
