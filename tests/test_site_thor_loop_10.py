"""Task 0583c (cut from test_site_projects.py by task 0877a: pieces of at most 5 minutes): two windows of
frames of Thor's loop clash-checked. The set-up and the check: test_site_projects.py."""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import pytest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
pytest.importorskip("OCP")
import make_site_projects as msp  # noqa: E402
from site_projects import a4, ceb, fetch, thor  # noqa: E402

from test_site_projects import (THOR_PIECES, check_thor_piece, thor_built)  # noqa: E402,F401
SPLIT_FROM = "test_site_projects"  # task 0877a: a lane run that picks that file picks this one too


@pytest.mark.parametrize("piece", range(9, THOR_PIECES, 10))
def test_thor_loop_has_no_clash(thor_built, piece):
    check_thor_piece(thor_built, piece)
