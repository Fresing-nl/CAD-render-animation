"""Perching pigeons."""
from functools import partial

from . import life_birds as bird
from .life import Kind

KIND = Kind("pigeon", "Pigeons", lambda w: not w.sea,
            partial(bird.perch_paths, species="pigeon"), partial(bird.shape, species="pigeon"), 0.5, 52.)
