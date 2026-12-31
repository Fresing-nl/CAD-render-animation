"""The plain parts of a cab (task 0903a) for the tests of the slots: one quick, square part per slot. Since task 0903b the app's shelf holds real parts instead; ``plain_parts`` puts these
beside them for the tests of one file and takes them off again."""
import pytest

from fresing_render.core.vehicles import truck_frame as TF
from fresing_render.core.vehicles.cab_parts._plain import CABS


@pytest.fixture(scope="module", autouse=True)
def plain_parts():
    for p in CABS:
        TF.SHELF.add(p)
    yield
    for p in CABS:
        TF.SHELF.drop(p.role, p.id)
