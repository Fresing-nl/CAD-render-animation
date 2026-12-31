"""1019c. Count all placed triangles on the Close-up trucks."""

SECS = 158      # until a run has recorded it (task 1022)
import pytest

from test_truck_integration import CABS, F, M, V
from fresing_render.core.vehicles import assembly

SPLIT_FROM = "test_truck_integration"


def check_detail_limit(cab, level, limit, tmp_path):
    sp = V.random_spec(58, {"design": CABS}) if cab == "loaded_crane" else V.new("truck", design=cab)
    if cab == "truck_site":
        sp = V.change(sp, axles="8x4")
    lay = F.FRAME.layout(sp)
    whole = assembly.put_together(M.pieces_at(lay, level), lay.axle_list(), lay.size(), F.BUDGET, F.FAR, str(tmp_path), top=level)
    assert sum(len(whole.shapes[r.shape].data["near"]["T"]) for r in whole.rows["body"]) < limit


@pytest.mark.parametrize("cab", [*CABS, "loaded_crane"])
def test_close_limit(cab, tmp_path):
    check_detail_limit(cab, "close", 300000, tmp_path)
