import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# task 0294: a user who has not chosen a workspace starts in Essentials; the tests (written for every function) start
# where they always did. tests/test_workspaces_essentials.py takes this away for its own checks.
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")


# task 0524: Copy writes a clipboard file every app on the PC shares; each test gets its own folder, so one test's Copy
# never shows as "something to paste" in the next (and parallel pytest runs on one machine do not meet).
import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _own_clipboard_folder(tmp_path_factory, monkeypatch):
    monkeypatch.setenv("FRESING_CLIPBOARD_DIR", str(tmp_path_factory.mktemp("clipboard")))
    yield


@pytest.fixture(autouse=True)
def _pick_row_back_to_one():
    """Task 0553b: the level row is a preference, not a scene field: a test that moved it does not leave it moved."""
    yield
    mod = sys.modules.get("fresing_render.blender.prefs")
    if mod is not None:
        try:
            p = mod.get()
            if p is not None and p.pick_level != "L1":
                p.pick_level = "L1"
        except Exception:  # noqa: BLE001 – no bpy context left
            pass
