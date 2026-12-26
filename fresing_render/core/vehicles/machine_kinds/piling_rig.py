"""Piling rigs (task 0891g): 45 and 72 t, a hydraulic hammer on a leaning mast. Sizes: ``tasks/0891/REF-machines.md`` g.

The 72 t rig is after a real size class (mast to 19.5 m, tracks 3.49 m wide on the road); the 45 t one is an estimate, that rig made smaller.
"""
from __future__ import annotations

from ..machine_frame import Klass
from .drill_rig import OLD, machine, r

SIZES = (Klass("45", "45 t", 45.0, r(.76, 3.30, 2.80, .40, .39, .60, 2.95, house=2.86, bay=.72, cab=-.50, mast=20.0, saddle=9.6), 3),
         Klass("72", "72 t", 72.0, r(.92, 4.10, 3.49, .45, .45, .80, 3.24, house=2.90, bay=.61, cab=-.50, mast=20.15, saddle=9.6), 4))

MODULE = machine("piling_rig", "Piling rig", ("piling_mast", "piling_mast_lattice"), "RAL 5017", "Drives piles: a hammer slides on its long mast, that leans to every side.",
                 {"piling_72t": ("Piling rig, 72 t", {}), "piling_45t": ("Piling rig, 45 t, with sheet piles", {"size": "45", "arm": "piling_mast_lattice", "arm_pile": "sheet"}),
                  "piling_old": ("Piling rig of the eighties, 45 t", {"size": "45", "arm": "piling_mast_lattice", "arm_pile": "concrete", **OLD})}, {"size": "72", "things": ("beacon",)}, SIZES)
