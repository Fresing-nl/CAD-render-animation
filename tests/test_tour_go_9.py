"""Task 0059 (cut from test_tour.py by task 0877a: pieces of at most 5 minutes): one tenth of the tour's sets
are made, every stop's Go sets it up and its check passes. The set-up and checks: test_tour.py."""

import glob
import json
import os
import pytest
import steady
from fresing_render.blender import tour
from fresing_render.importer import packed
from fresing_render.pccheck import core
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

from test_tour import (built, check_build, check_go, check_no_absolute_output, part_sets)  # noqa: E402,F401
SPLIT_FROM = "test_tour"  # task 0877a: a lane run that picks that file picks this one too


SETS_HERE = part_sets(8)


@pytest.mark.parametrize("piece", [8])
def test_the_tour_builds_every_project(built, piece, record_property):
    check_build(built, SETS_HERE, record_property)


@pytest.mark.parametrize("stop_id", [s.id for s in tour.STOPS if s.set in SETS_HERE])
def test_go_sets_the_stop_up_and_its_check_passes(built, stop_id):
    check_go(built, stop_id)


@pytest.mark.parametrize("set_id", SETS_HERE)
def test_no_learning_project_stores_an_absolute_output_folder(built, set_id):
    check_no_absolute_output(built, set_id)
