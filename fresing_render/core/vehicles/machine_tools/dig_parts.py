"""The ends of the hoses of an excavator's tool, for every tool alike (task 0908e; ``_dig.fed`` puts them)."""
from __future__ import annotations

from ._dig import d_clips, d_plugs, pieces

MODULE = pieces("dig_parts", "Hose ends", {"plugs": d_plugs, "clips": d_clips})
