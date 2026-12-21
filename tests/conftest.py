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


# ---- task 0788 (prototype branch only): on GitHub every file in a process of its own, with what it uses recorded
def pytest_cmdline_main(config):
    if os.environ.get("FR_EACH") or not os.environ.get("GITHUB_ACTIONS") or os.environ.get("FRESING_DEMO_MADE") \
            or os.environ.get("PYTEST_XDIST_WORKER") or os.environ.get("FR_DEPS") == "0":
        return None
    import sysconfig
    import tempfile
    sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "testsel"))
    import collect
    import each
    import rec
    rec.install_pth(sysconfig.get_paths()["purelib"])
    out = tempfile.mkdtemp(prefix="frdeps_")
    shards = ["-p", "ci_shard"] if os.environ.get("FR_SHARDS") is not None else []
    code = each.run([a for a in config.args], n=4 if getattr(config.option, "numprocesses", None) else 1,
                    junit=config.option.xmlpath or "", rec=out, opts=shards)
    collect.show(out)
    return code
