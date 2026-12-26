"""Cut from test_render_kit.py by task 0877a (pieces of at most 5 minutes): the small run of the kit with the
press. The helpers and the run with Thor: test_render_kit.py."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import time
import zipfile
import pytest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

from test_render_kit import (_kit_small)  # noqa: E402,F401
SPLIT_FROM = "test_render_kit"  # task 0877a: a lane run that picks that file picks this one too


def test_kit_end_to_end_small_press(tmp_path):
    """The press: the project made in the weather asked for, its still, its product video (taking the DRAWER apart)
    rendered with a poster, in the zip."""
    log, names, info, videos = _kit_small(tmp_path, "ceb_press")
    assert "weather: Clear day" in log
    assert "motion: 2 joints, 2 cylinders" in log
    assert {"ceb_press_iso_left.jpg", "ceb_press_product.mp4", "ceb_press_product_poster.jpg"} <= names
    assert videos["ceb_press_product.mp4"]["video"] == "product"
    assert info["models"]["ceb_press"]["credit"].startswith("CEB Press")
    assert "take-apart" not in log, "the product video left out the take-apart of DRAWER"
    assert "small test: DRAWER is chosen" in log
