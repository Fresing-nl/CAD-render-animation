"""Perching cormorants."""
from functools import partial

from . import life_birds as bird
from .life import Kind

KIND = Kind("cormorant", "Cormorants", lambda w: w.sea or w.extra.get("coast", False),
            partial(bird.perch_paths, species="cormorant"), partial(bird.shape, species="cormorant"), 1.06, 52.)
