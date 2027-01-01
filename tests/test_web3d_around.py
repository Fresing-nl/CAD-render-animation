"""What stands round the machine on the web 3D page (task 0852n), without Blender: limits, the ground's picture, the
export's honest time, and the page's script without it."""

import os

import numpy as np

from fresing_render.core import web3d_around as A
from fresing_render.core import web3d_env as env


def test_a_wide_grounds_picture_is_fine_at_the_machine_and_stays_inside():
    xy = np.array([(0, 0), (1, 0), (3000, 0), (3001, 0), (-3000, 3000), (0, 9000)], float)
    uv = A.sheet_uv(xy, (0, 0), 4300.0)
    assert np.allclose(uv[0], 0.5) and uv.min() >= 0.0 and uv.max() <= 1.0
    near, far = uv[1, 0] - uv[0, 0], uv[3, 0] - uv[2, 0]
    assert near * A.SHEET_PX > 8 and near > 50 * far > 0


def test_the_nearest_go_along_until_the_limit():
    keep = A.take(np.array([30.0, 10.0, 20.0, 40.0]), np.array([100, 100, 100, 100]), 250)
    assert keep.tolist() == [False, True, True, False]
    assert not A.take(np.array([1.0]), np.array([10]), 0).any()


def test_without_an_export_on_this_pc_the_time_is_a_range(tmp_path):
    t = A.Times(str(tmp_path / "t.json"))
    lo, hi, known = t.span({"light CPU": 120.0, "rest": 10.0})
    assert not known and lo == 130.0 and hi == 1300.0          # "about 2 min" once took 22: the range holds it
    assert A.span_words(lo, hi, known) == "2 – 22 min"


def test_the_time_follows_this_pcs_last_export(tmp_path):
    p = str(tmp_path / "t.json")
    t = A.Times(p)
    assert t.note("light CPU", 120.0, 1200.0) and t.note("rest", 10.0, 20.0)
    t.save()
    lo, hi, known = A.Times(p).span({"light CPU": 60.0, "rest": 10.0})
    assert known and lo == hi == 620.0 and A.span_words(lo, hi, known) == "about 10 min"
    _lo, _hi, known = A.Times(p).span({"light GPU": 60.0, "rest": 10.0})
    assert not known                                           # another device was never timed
    assert not t.note("rest", 10.0, 0.1) and not t.note("other", 10.0, 10.0)


def test_a_broken_file_or_folder_only_means_a_range(tmp_path):
    p = tmp_path / "t.json"
    for text in ("", "[1]", '{"rest": "x"}', '{"rest": -1}', '{"rest": NaN}', '{"rest": true}'):
        p.write_text(text, encoding="utf-8")
        assert A.Times(str(p)).ratio == {}
    t = A.Times(str(tmp_path / "none" / "t.json"))
    t.note("rest", 1.0, 2.0)
    t.save()                                                   # no folder: nothing raised


def test_words():
    assert A.adds_words(0.4) == "5 s" and A.adds_words(31) == "30 s" and A.adds_words(150) == "2 min"
    assert A.span_words(3, 30, False) == "5 – 30 s" and A.span_words(60, 600, False) == "60 s – 10 min"


def test_a_page_without_it_has_none_of_its_script():
    with open(os.path.join(os.path.dirname(env.__file__), "..", "web", "fr_page.js"), encoding="utf-8") as fh:
        marked = [ln for ln in fh.read().splitlines() if env.AROUND_LINE in ln]
    assert len(marked) > 10
    plain = env.page_script({})
    assert env.AROUND_LINE not in plain and "fr_ar" not in plain and "ST.around" not in plain
    assert "fr_ar" in env.page_script({"around": {"floor": 0}})
