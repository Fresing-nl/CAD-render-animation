"""Task 0357: Fresing Settings > Assets in Blender – the pack found or not (0354's made-up test pack), its facts, Check
the pack (a good pack, a changed file, a missing file), the switch for new projects (stored, kept over a restart,
wired to ``assets.use_pack``), the Client view (facts only), the words of hunt 9's row 30 in the Settings files.
The tab clicked in a real window: tools/ui_test_settings_assets.py."""

import json
import os
import shutil

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.core import assets_pack as ap  # noqa: E402
from fresing_render.core import settings_file as sf  # noqa: E402
from fresing_render.pccheck import assets_test_pack as tp  # noqa: E402


class Rec:
    """A layout that writes down what is drawn: label texts, operators with their values, props with their state."""

    def __init__(self, log=None, enabled=True):
        self.log = log if log is not None else {"labels": [], "ops": [], "props": []}
        self.enabled = enabled

    def __setattr__(self, name, value):
        object.__setattr__(self, name, value)

    def _child(self):
        return Rec(self.log, self.enabled)

    def label(self, text="", **_k):
        self.log["labels"].append(text)
        return self

    def operator(self, idname, text="", **_k):
        o = type("Op", (), {})()
        self.log["ops"].append((idname, text, o))
        return o

    def prop(self, owner, name, text=None, **_k):
        self.log["props"].append((name, self.enabled, text))
        return self

    def __getattr__(self, name):
        if name in ("row", "column", "box", "split", "grid_flow"):
            return lambda *a, **k: self._child()
        return lambda *a, **k: self


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    d = tmp_path_factory.mktemp("settings assets")
    os.environ["FRESING_SETTINGS_FILE"] = str(d / "config é" / sf.FILE_NAME)
    os.environ["FRESING_USAGE_FILE"] = str(d / "fresing_usage.json")
    fresing_render.register()
    from fresing_render.blender import prefs, settings_store
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    settings_store.forget()
    settings_store.load()
    yield
    fresing_render.unregister()
    for k in ("FRESING_SETTINGS_FILE", "FRESING_USAGE_FILE"):
        os.environ.pop(k, None)


@pytest.fixture(scope="module")
def pack_dir(tmp_path_factory):
    folder = str(tmp_path_factory.mktemp("pack") / ap.FOLDER)
    tp.make(folder, "1.0.0")
    return folder


@pytest.fixture()
def use(monkeypatch):
    """use(folder) points the app at a pack (or an empty folder) and reads it again."""
    from fresing_render.blender import assets, ops_assets
    monkeypatch.setitem(assets.STATE, "notes", [])

    def go(folder):
        monkeypatch.setenv(ap.ENV, folder)
        assets.forget()
        ops_assets.reset()
        return assets.registry()
    yield go
    assets.forget()
    ops_assets.reset()


@pytest.fixture()
def prefs_on():
    from fresing_render.blender import prefs
    p = prefs.get()
    was = p.assets_use
    p.assets_use = True
    yield p
    p.assets_use = was


def draw(locked=False, monkeypatch=None):
    from fresing_render.blender import ui_assets
    rec = Rec()
    ui_assets.draw_assets(rec, bpy.context)
    return rec.log


def test_the_tab_is_there_and_draws(use, pack_dir):
    from fresing_render.blender import ui_settings
    keys = ui_settings.KEYS
    assert "assets" in keys and keys.index("assets") == keys.index("materials") + 1
    use(pack_dir)
    assert "assets" in ui_settings.draw_all(bpy.context)
    desc = bpy.ops.fresing.settings_tab.get_rna_type().description
    assert desc


def test_a_pack_shows_its_facts_and_buttons(use, pack_dir, prefs_on):
    use(pack_dir)
    log = draw()
    text = "\n".join(log["labels"])
    assert "Version:" in text and "1.0.0" in log["labels"] and "Items:" in text and "Size:" in text
    assert "Licence:" in text and "Place:" in " ".join(log["labels"])
    ops = {(i, t) for i, t, _o in log["ops"]}
    assert ("fresing.assets_check", "Check the pack") in ops
    assert ("fresing.open_file", "Open the licence") in ops and ("fresing.open_file", "Open the folder") in ops
    licence = next(o for i, t, o in log["ops"] if t == "Open the licence")
    assert os.path.isfile(licence.path) and licence.path.startswith(pack_dir)
    assert any(n == "assets_use" and on for n, on, _t in log["props"])         # the switch is usable


def test_no_pack_says_so_and_greys_the_switch(use, tmp_path, prefs_on):
    empty = tmp_path / "nothing"
    empty.mkdir()
    use(str(empty))
    log = draw()
    assert "No Fresing assets pack" in " ".join(log["labels"])
    assert not any(i == "fresing.assets_check" for i, _t, _o in log["ops"])
    assert [on for n, on, _t in log["props"] if n == "assets_use"] == [False]


def test_a_damaged_pack_gives_its_one_line(use, pack_dir, tmp_path):
    bad = tmp_path / "bad" / ap.FOLDER
    bad.mkdir(parents=True)
    (bad / ap.PACK_JSON).write_text("{ not json")
    use(str(bad))
    log = draw()
    assert "could not be read" in " ".join(log["labels"])


def test_check_the_pack_good_changed_and_missing(use, pack_dir, tmp_path):
    from fresing_render.blender import ops_assets
    folder = str(tmp_path / "copy" / ap.FOLDER)
    shutil.copytree(pack_dir, folder)
    use(folder)
    good = ops_assets.check_now()
    assert good.startswith("Checked ") and "all there and unchanged" in good and ops_assets.STATE["ok"] is True
    target = ap.read(folder, "99.0.0").pack
    rel = next(r for r in sorted(target.files) if r.endswith(".blend"))
    full = os.path.join(folder, rel)
    with open(full, "ab") as f:
        f.write(b"x")
    changed = ops_assets.check_now()
    assert ops_assets.STATE["ok"] is False and rel in changed and "1 problem" in changed
    os.remove(full)
    gone = ops_assets.check_now()
    assert "is missing" in gone and rel in gone


def test_the_check_button_runs_and_its_answer_is_drawn(use, pack_dir):
    from fresing_render.blender import ops_assets
    use(pack_dir)
    assert bpy.ops.fresing.assets_check() == {"FINISHED"}              # a background Blender checks at once
    assert ops_assets.STATE["ok"] is True
    log = draw()
    assert any(t.startswith("Checked ") for t in log["labels"])


def test_check_without_a_pack_is_refused_in_plain_words(use, tmp_path):
    from fresing_render.blender import ops_assets
    empty = tmp_path / "none"
    empty.mkdir()
    use(str(empty))
    assert bpy.ops.fresing.assets_check() == {"CANCELLED"}
    assert "No Fresing assets pack" in ops_assets.STATE["text"]


def test_the_switch_is_wired_to_the_new_projects_source(use, pack_dir, prefs_on):
    from fresing_render.blender import assets
    use(pack_dir)
    assert assets.SWITCH["read"] is not None and assets.use_pack() is True
    assert assets.new_source() == "pack"
    prefs_on.assets_use = False
    assert assets.use_pack() is False and assets.new_source() == "code"
    prefs_on.assets_use = True
    assert assets.new_source() == "pack"


def test_the_switch_is_kept_over_a_restart(prefs_on):
    from fresing_render.blender import settings_store
    settings_store.load()
    prefs_on.assets_use = False
    assert settings_store.save()
    assert json.load(open(settings_store.path(), encoding="utf-8"))["settings"] == {"assets_use": False}
    prefs_on.assets_use = True
    settings_store.forget()
    settings_store.load()
    assert prefs_on.assets_use is False
    prefs_on.assets_use = True
    settings_store.save()


def test_a_project_keeps_its_own_source_when_the_switch_changes(use, pack_dir, prefs_on):
    from fresing_render.blender import assets
    use(pack_dir)
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    assets.stamp_new_project()
    assert assets.source(scene) == "pack"
    prefs_on.assets_use = False
    assert assets.source(scene) == "pack"                             # opened / made projects keep their source
    assert "This project uses the Fresing assets pack 1.0.0" in " ".join(draw()["labels"])


def test_the_client_view_shows_facts_but_greys_the_switch(use, pack_dir, prefs_on, monkeypatch):
    from fresing_render.blender import lock
    use(pack_dir)
    monkeypatch.setattr(lock, "scene_locked", lambda context: True)
    log = draw()
    assert "Version:" in "\n".join(log["labels"])                       # the facts stay
    assert [on for n, on, _t in log["props"] if n == "assets_use"] == [False]
    assert "Client view" in " ".join(log["labels"])
    assert not lock.allowed("fresing.assets_check")                     # the button is refused there (poll by the app)
    assert lock.allowed("fresing.open_file")                            # the licence can still be read


def test_the_switch_has_its_tooltip_without_a_word_about_paying():
    from fresing_render.blender import prefs
    prop = prefs.FRESING_AP_prefs.bl_rna.properties["assets_use"]
    low = prop.description.lower()
    assert "slow pc" in low and "testing" in low and "keep the looks they were made with" in low
    assert not any(w in low for w in ("pay", "buy", "licen", "price"))
    assert prop.name == "Use the Fresing assets pack for new projects"
    check = bpy.ops.fresing.assets_check.get_rna_type().description
    assert check.startswith("Reads every file")


# ---- the words of hunt 9, row 30, in the files of this task ----

def test_general_has_no_cut_labels():
    from fresing_render.blender import prefs
    rec = Rec()
    prefs.draw_general(rec, prefs.get())
    labels = rec.log["labels"]
    assert "Folders for models, logos, rule sets …" in labels            # its own line, the button under it
    ops = rec.log["ops"]
    assert any(i == "fresing.settings_tab" and t == "Locations" for i, t, _o in ops)


def test_the_graphics_choice_has_its_own_line():
    from fresing_render.blender import gpu_choice
    rec = Rec()
    gpu_choice.draw_settings(rec)
    assert "Render on" in rec.log["labels"]
    assert not any(t == "Render on" for _i, t, _o in rec.log["ops"])


def test_backups_names_its_folder_and_can_open_it(tmp_path, monkeypatch):
    from fresing_render.blender import backups, prefs
    folder = tmp_path / "Backups é"
    folder.mkdir()
    monkeypatch.setattr(backups, "shown_folder", lambda project_path: str(folder))      # task 0706: no probe
    rec = Rec()
    prefs.draw_backups(rec, prefs.get())
    assert "Backups go to:" in " ".join(rec.log["labels"])
    opened = [o for i, t, o in rec.log["ops"] if i == "fresing.open_file" and t == "Open folder"]
    assert opened and opened[0].path == str(folder)
    monkeypatch.setattr(backups, "shown_folder", lambda project_path: str(folder / "later"))
    rec = Rec()
    prefs.draw_backups(rec, prefs.get())
    assert not any(t == "Open folder" for _i, t, _o in rec.log["ops"])
    assert "made with the first backup" in " ".join(rec.log["labels"])
