"""Task 0848: the built-in cranes' models are shipped packed (``<class>.step.gz``). Everything keeps speaking of
``<class>.step`` – the library, a project made before, a copy for the user – and a crane's drum is drawn at its own size."""

from __future__ import annotations

import gzip
import json
import os

import pytest

from fresing_render.core import lifting_library as LL
from fresing_render.core import lifting_reeve as RV
from fresing_render.importer import packed, runner, step_meta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIFT = os.path.join(ROOT, "fresing_render", "data", "lifting")
KB = os.path.join(LIFT, "KB-20", "KB-20.step")


def test_a_packed_file_goes_by_its_own_name(tmp_path):
    a = tmp_path / "Ä crane.step"
    a.write_text("ISO-10303-21; hello", encoding="utf-8")
    text = a.read_bytes()
    one = packed.pack(str(a))
    first = open(one, "rb").read()
    assert one == str(a) + ".gz" and not a.exists() and gzip.decompress(first) == text
    assert packed.on_disk(str(a)) == one and packed.isfile(str(a)) and packed.read_bytes(str(a)) == text
    out = tmp_path / "out"
    out.mkdir()
    assert open(packed.plain(str(a), str(out)), "rb").read() == text
    assert packed.name_of("KB-20.step.gz") == "KB-20.step" and packed.name_of("notes.gz") == "notes.gz"
    a.write_bytes(b"the user's own")                             # a file that lies there is always used first
    assert packed.on_disk(str(a)) == str(a) and packed.read_bytes(str(a)) == b"the user's own"
    a.write_bytes(text)
    assert open(packed.pack(str(a)), "rb").read() == first       # the same content, the same bytes: no needless change in git
    assert not packed.isfile(str(tmp_path / "gone.step")) and not packed.isfile("")


def test_the_library_names_them_as_ever():
    items = LL.list_items(None)
    assert len(items) == 12
    for it in items:
        assert it.ok and it.model.endswith(f"{it.cls}.step") and not os.path.exists(it.model) and packed.isfile(it.model)
    assert not [f for _d, _s, fs in os.walk(LIFT) for f in fs if f.endswith(".step")]


def test_the_quick_look_and_the_cache_key_read_the_packed_file(tmp_path):
    info = step_meta.scan(KB)
    plain = packed.copy(KB, str(tmp_path / "KB-20.step"))
    assert {k: v for k, v in info.items() if k not in ("path", "size", "mtime", "file", "seconds")} == {
        k: v for k, v in step_meta.scan(plain).items() if k not in ("path", "size", "mtime", "file", "seconds")}
    assert runner.cache_key(KB, "draft", "Z") != runner.cache_key(plain, "draft", "Z")


def test_a_copy_for_the_user_is_a_plain_file(tmp_path):
    folder = str(tmp_path)
    it = next(i for i in LL.list_items(None) if i.cls == "KB-20")
    copy = LL.copy_item(it, folder, "My KB")
    assert copy.model.endswith("My KB.step") and os.path.isfile(copy.model)
    with open(copy.model, "rb") as fh:
        assert fh.read(12) == b"ISO-10303-21"


@pytest.mark.parametrize("name", sorted(os.listdir(LIFT)))
def test_the_drum_is_the_cranes_own(name):
    with open(os.path.join(LIFT, name, f"{name}.json"), encoding="utf-8") as fh:
        d = json.load(fh)
    drum = d["reeving"]["drum"]
    rv = RV.from_data(d["reeving"], d["hook_blocks"][0]["falls"])
    assert (rv.drum_r * 1000.0, rv.drum_w * 1000.0) == pytest.approx((drum["r"], drum["w"]))
    assert (drum["r"], drum["w"]) != (300.0, 800.0) and rv.drum_r > 7 * rv.rope_d


def test_a_file_without_a_drum_size_keeps_the_usual_one():
    rv = RV.from_data({"head_r": 250.0, "block_r": 200.0}, 4)
    assert (rv.drum_r, rv.drum_w) == pytest.approx((0.3, 0.8))
