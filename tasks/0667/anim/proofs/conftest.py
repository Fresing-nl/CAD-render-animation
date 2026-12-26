# 0667 anim proofs: the same set-up as tests/conftest.py (workspace start, own clipboard folder).
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")
import pytest


@pytest.fixture(autouse=True)
def _own_clipboard_folder(tmp_path_factory, monkeypatch):
    monkeypatch.setenv("FRESING_CLIPBOARD_DIR", str(tmp_path_factory.mktemp("clipboard")))
    yield
