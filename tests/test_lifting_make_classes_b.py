"""Cut from test_lifting_make.py by task 0877a (pieces of at most 5 minutes): half of the classes, made from
their own numbers, match the shipped class. The check: test_lifting_make.py."""

from __future__ import annotations

import json
import os
import random
import time
import numpy as np
import pytest
from fresing_render.core import lifting_library as LL
from fresing_render.importer import packed
from fresing_render.lifting_model import classes as C
from fresing_render.lifting_model import equipment as E
from fresing_render.lifting_model import params as P

from test_lifting_make import (check_made_from_class_numbers)  # noqa: E402,F401
SPLIT_FROM = "test_lifting_make"  # task 0877a: a lane run that picks that file picks this one too


@pytest.mark.parametrize("name", list(C.CLASSES)[1::2])
def test_made_from_class_numbers_matches_the_shipped_class(name, tmp_path):
    check_made_from_class_numbers(name, tmp_path)
