"""0978d – update boundaries, interrupted writes and files left in an old pack."""

import json
import os
from types import SimpleNamespace

import pytest

from fresing_render import update_helper as helper
from fresing_render.core import assets_install as assets
from fresing_render.core import updates


def test_minimum_blender_version_is_included_maximum_is_excluded():
    item = {"id": "fresing_render", "version": "1.0.0",
            "blender_version_min": "5.2.0", "blender_version_max": "5.3.0"}
    index = {"data": [item]}
    assert updates.pick_package(index, blender_version=(5, 2, 0)) == (item, item)
    assert updates.pick_package(index, blender_version=(5, 3, 0)) == (None, item)
    assert updates.archive_url("", "./app.zip") == ""


def test_another_download_stays_for_a_day(tmp_path, monkeypatch):
    path = tmp_path / f"p{os.getpid() + 1}-app.zip.part"
    path.write_bytes(b"partial")
    os.utime(path, (100, 100))
    monkeypatch.setattr(helper, "pid_alive", lambda pid: True)
    updates.clear_downloads(str(tmp_path), now=100 + 24 * 3600 - 1)
    assert path.read_bytes() == b"partial"
    updates.clear_downloads(str(tmp_path), now=100 + 24 * 3600 + 1)
    assert not path.exists()


def test_download_progress_and_stop_between_chunks(tmp_path):
    source, dest = tmp_path / "source.zip", tmp_path / "app.zip"
    block = 1024**2
    source.write_bytes(bytes(block + 7))
    dest.write_bytes(b"previous")
    seen = []
    with pytest.raises(updates.OfflineError):
        updates.download(str(source), str(dest), allowed=lambda: not seen,
                         progress=lambda done, total: seen.append((done, total)))
    assert seen == [(block, block + 7)]
    assert dest.read_bytes() == b"previous"
    assert set(tmp_path.iterdir()) == {source, dest}


def test_only_the_last_install_attempt_counts(tmp_path):
    ext = str(tmp_path / "app")
    first = f"STATUS Reinstalled app\nException in module register(): {ext}/__init__.py\n"
    last = "STATUS Installed app\n"
    assert not helper.not_switched_on(first + last, ext)
    assert helper.installed_in_words(last)
    assert not helper.installed_in_words(last + "Traceback (most recent call last):\n")
    full = OSError()
    full.winerror = 112  # ERROR_DISK_FULL
    assert helper.reason(full) == "the disk is full"


def test_installer_lock_expires_after_one_minute(tmp_path, monkeypatch):
    lock = tmp_path / ".blender_ext" / "index.lock"
    lock.parent.mkdir()
    lock.touch()
    os.utime(lock, (100, 100))
    monkeypatch.setattr(helper, "time", SimpleNamespace(time=lambda: 100 + 60))
    helper.drop_lock({"ext_dir": str(tmp_path / "app")})
    assert not lock.exists()


def test_layout_rollback_undoes_both_a_creation_and_a_deletion(tmp_path, monkeypatch):
    (tmp_path / "old").write_bytes(b"original")
    folder = str(tmp_path)
    changes = [("old", None, b"original"), ("added", b"new", None)]
    replace = helper._replace

    def refuse_last(src, dst):
        if dst == str(tmp_path / "last"):
            raise PermissionError("locked")
        replace(src, dst)

    monkeypatch.setattr(helper, "_replace", refuse_last)
    with pytest.raises(PermissionError):
        helper._write_files(folder, changes + [("last", b"end", None)])
    assert [p.name for p in tmp_path.iterdir()] == ["old"]
    assert (tmp_path / "old").read_bytes() == b"original"
    helper._write_files(folder, changes)
    assert not (tmp_path / "old").exists()
    assert (tmp_path / "added").read_bytes() == b"new"


@pytest.fixture
def listing():
    return {"format": "fresing-assets-listing", "version": "1.1.0", "file": "FresingAssets-1.1.0.zip",
            "url": "https://cdn.example.com/pack.zip", "bytes": 20_000_000, "sha256": "a" * 64,
            "app_min": "1.2.0", "changes": ""}


def test_asset_listing_and_zip_have_different_size_limits(listing):
    # The listing may fill 1 MiB. The zip must be strictly smaller than 2 GiB.
    raw = json.dumps(listing).encode().ljust(1024**2)
    assert assets.parse_listing(raw)[0] is not None
    assert assets.parse_listing(raw + b" ")[0] is None
    assert assets.read_listing(dict(listing, bytes=2 * 1024**3 - 1))[0] is not None
    assert assets.read_listing(dict(listing, bytes=2 * 1024**3))[0] is None


def test_asset_offer_at_the_minimum_app_version(listing, tmp_path):
    offer = assets.offer(listing, "1.0.0", "1.2.0")
    assert offer["state"] == "available"
    # Decimal MB on the download page, bytes for checking the file.
    assert "20 MB" in offer["line"] and offer["bytes"] == 20_000_000
    assert assets.offer(listing, "1.0.0", "1.2.0", allowed=False)["state"] == "off"
    assert assets.zip_address(str(tmp_path / "index.json"), listing) == str(tmp_path / "FresingAssets-1.1.0.zip")


@pytest.mark.parametrize("change", ["edited", "added"])
def test_cleaning_an_old_pack_keeps_late_edits_and_the_inventory(tmp_path, change):
    root = str(tmp_path)
    item, inventory = tmp_path / "sample", tmp_path / "list"
    item.write_bytes(b"pack")
    inventory.write_bytes(b"sample")
    look = assets._look(root)
    stamps = {p.name: (p.stat().st_size, p.stat().st_mtime_ns) for p in (item, inventory)}
    user = item if change == "edited" else tmp_path / "other"
    user.write_bytes(b"my changes")
    assert not assets._clear(root, stamps, look, last=("list",))
    assert user.read_bytes() == b"my changes"
    assert inventory.read_bytes() == b"sample"
