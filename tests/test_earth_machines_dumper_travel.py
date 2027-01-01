"""Travel checks for alternating machine types, second set."""

SECS = 232      # until a run has recorded it (task 1022)
import pytest
import test_earth_machines as T

SPLIT_FROM = "test_earth_machines"


@pytest.mark.parametrize('kind', T.KINDS[1::2])
def test_every_look_and_every_end_stays_clear(kind):
    T.every_look_and_every_end_stays_clear(kind)
