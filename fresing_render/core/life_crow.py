"""Perching crows."""
from functools import partial

from . import life_birds as bird
from .life import Kind

KIND = Kind("crow", "Crows", lambda w: not w.sea,
            partial(bird.perch_paths, species="crow"), partial(bird.shape, species="crow"), 0.71, 52.)
