"""Clearance at the open doors."""

SECS = 64      # until a run has recorded it (task 1022)

import pytest
import test_earth_skids as T

SPLIT_FROM = "test_earth_skids"


def test_the_crawler_loaders_door_opens_beside_the_machine():
    T.the_crawler_loaders_door_opens_beside_the_machine()


@pytest.mark.parametrize('kind,size', [q for q in sorted(T.REAL) if q[0] in T.ROOMY])
def test_the_front_door_opens_between_the_arms(kind, size):
    T.the_front_door_opens_between_the_arms(kind, size)
