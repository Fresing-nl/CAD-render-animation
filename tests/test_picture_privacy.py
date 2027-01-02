"""1013g – failures with a private material and support for just the last picture."""

SECS = 17      # until a run has recorded it (task 1022)

import re
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_network_table():
    page = (ROOT / "docs/COMPANY-USE.md").read_text(encoding="utf-8")
    assert page == (ROOT / "fresing_render/licenses/COMPANY-USE.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (\d+) \|", page, re.M)
    assert list(map(int, rows)) == list(range(1, len(rows) + 1))
    assert "apart from the one update check" not in page
    assert "/types" in page and "/assets?type=hdri&limit=1" in page


@pytest.mark.parametrize("start", [True, False])
def test_failed_material_picture(tmp_path, monkeypatch, capsys, start):
    pytest.importorskip("bpy")
    from fresing_render.blender import material_picker as picker
    from fresing_render.core.material_files import Entry

    folder = tmp_path / "CustomerA"
    folder.mkdir()
    keep = folder / "picture.png"
    keep.write_bytes(b"earlier picture")
    item = Entry(key="own:12345678", name="CustomerA", folder=str(folder),
                 blend=str(folder / "CustomerA.blend"), blend_material="CustomerA blue")
    monkeypatch.setattr(picker.tempfile, "tempdir", str(tmp_path))
    if not start:
        def refused(*args):
            raise OSError("CustomerA could not start " + str(folder))
        monkeypatch.setattr(picker, "_spawn", refused)
    assert picker.make_picture(item) is start
    if start:
        job = picker._S["jobs"][-1]
        proc = job["proc"]
        proc.wait(timeout=90)
        work = Path(job["dir"])
        records = {p.name for p in work.iterdir()}
        picker._watch_jobs()
        assert proc.returncode and not picker.picture_busy(item.key)
        assert records.isdisjoint({"status.json", "log.txt"})
        assert proc not in picker._HELPERS
    assert not list(tmp_path.glob("fr_matpic_*"))
    assert keep.read_bytes() == b"earlier picture"
    output = capsys.readouterr().out
    assert "material picture" in output and "CustomerA" not in output and str(tmp_path) not in output
    if start:
        assert "material file" in output


@pytest.fixture
def pictures(tmp_path, monkeypatch):
    bpy = pytest.importorskip("bpy")
    from fresing_render.blender import last_picture
    monkeypatch.setattr(bpy.utils, "user_resource", lambda kind: str(tmp_path))
    return last_picture


def test_help_menu_opens_the_preview(pictures):
    bpy = pytest.importorskip("bpy")
    button = pictures.FRESING_OT_picture_support
    bpy.utils.register_class(button)
    try:
        assert pictures._picture_help not in bpy.types.TOPBAR_MT_help._dyn_ui_initialize()
        calls = []
        row = SimpleNamespace(operator=lambda name, **kwargs: calls.append((name, row.operator_context)))
        pictures._picture_help(SimpleNamespace(layout=SimpleNamespace(row=lambda: row)), None)
        assert calls == [(button.bl_idname, "INVOKE_DEFAULT")]
        assert bpy.ops.fresing.picture_support("EXEC_DEFAULT") == {"CANCELLED"}
    finally:
        bpy.utils.unregister_class(button)
    assert pictures._picture_help not in bpy.types.TOPBAR_MT_help._dyn_ui_initialize()


def test_preview_only_the_last_picture_and_copy_exactly_that(pictures, tmp_path):
    pictures.log("saved in 7.9 s, 9.1 s after the render: /home/Other/CustomerA.png")
    pictures.log(r"saved in 0.4 s, 1.2 s after the render: C:\Users\Person B\CustomerB\Crane.png")
    raw = (tmp_path / pictures.LOG_FILE).read_text(encoding="utf-8")
    assert "CustomerA" in raw and "CustomerB" in raw
    wm = SimpleNamespace(clipboard="previous", invoke_props_dialog=lambda *a, **k: {"RUNNING_MODAL"})
    context = SimpleNamespace(window_manager=wm)
    lines = []
    op = SimpleNamespace(layout=SimpleNamespace(label=lambda text: lines.append(text)), report=lambda *a: None)
    button = pictures.FRESING_OT_picture_support
    assert button.execute(op, context) == {"CANCELLED"}  # no preview
    assert button.invoke(op, context, None) == {"RUNNING_MODAL"}
    button.draw(op, context)
    assert wm.clipboard == "previous"
    pictures.log("saved by hand: /home/Another/Third.png")
    assert button.execute(op, context) == {"FINISHED"}
    assert wm.clipboard == "\n".join(lines)
    assert "0.4 s" in wm.clipboard and "1.2 s" in wm.clipboard
    assert not any(word in wm.clipboard for word in ("7.9", "Other", "Customer", "Person", "Crane", "Third", "\\", "/"))


@pytest.mark.parametrize("line, expected", [
    ("Not saved: the disk is full (//Private/share/name.png)", "the disk is full"),
    ("Not saved: Private.blend could not load (Private)", "Not saved"),
    ("Stopped – nothing saved (Private)", "Stopped"),
    (r"Save picture… to \\Private\share\file.png failed: ValueError('Private')", "failed"),
    ("saved by hand: /home/Private/name.png", "saved by hand"),
    ("Private was refused: OSError('Private')", "refused"),
])
def test_never_copy_free_text(pictures, line, expected):
    pictures.log(line)
    safe = pictures.support_excerpt()
    assert expected in safe and "Private" not in safe and "share" not in safe


def test_no_older_entry_if_latest_is_unreadable(pictures, tmp_path):
    assert not pictures.support_excerpt()
    wm = SimpleNamespace(clipboard="previous")
    op = SimpleNamespace(report=lambda *args: None)
    button = pictures.FRESING_OT_picture_support
    assert button.invoke(op, SimpleNamespace(window_manager=wm), None) == {"CANCELLED"}
    assert wm.clipboard == "previous"
    pictures.log("saved by hand: /home/Private/Other.png")
    with (tmp_path / pictures.LOG_FILE).open("ab") as f:
        f.write(b"broken \xff Private")
    assert not pictures.support_excerpt()
