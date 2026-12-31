"""0978d – which backup is offered, which queue copies may go, and the numbers the user sees."""

import os
from datetime import datetime
from pathlib import Path

import pytest

from fresing_render.core import backups, queue_store as queue


def test_a_burst_of_backups_across_midnight(tmp_path):
    when = datetime(2026, 12, 31, 23, 59, 59)
    # Task 0983: the third one gets a count, not the next second – a name never says a time that has not come (in the list it
    # would stand above a backup made after it, and here it would even carry tomorrow's date).
    for stamp in ("2026-12-31 23-59", "2026-12-31 23-59-59", "2026-12-31 23-59-59 (2)"):
        path = Path(backups.free_name(str(tmp_path), "Block", when))
        assert path == tmp_path / f"Block backup {stamp}.blend"
        path.touch(exist_ok=False)


def test_one_projects_backups_in_two_places(tmp_path):
    local = tmp_path / "Backups"
    local.mkdir()
    team = str(tmp_path / "team")
    project = str(tmp_path / "Block.blend")
    shared = Path(backups.custom_folder(team, project))
    shared.mkdir(parents=True)
    first = shared / "Block backup 2026-01-01 09-00.blend"
    last = local / "Block backup 2026-01-01 10-00.blend"
    for path in (first, last, local / "Other backup 2026-01-01 11-00.blend"):
        path.touch()
    rows = backups.all_backups(project, str(tmp_path), team)
    assert [Path(row.path) for row in rows] == [last, first]


def test_units_change_at_the_first_whole_unit():
    assert backups.size_text(1024) == "1 kB"
    assert backups.size_text(1024**2) == "1 MB"
    assert backups.size_text(1024**3) == "1.0 GB"
    assert backups.age_text(24 * 60 * 60) == "1 day"


def test_recovery_compares_both_files_and_respects_the_offer_window():
    copy = backups.Backup("copy.blend", datetime(2026, 1, 1), size=1, mtime=102)
    # A two-second difference can be just the precision of the clock.
    assert not backups.newer_than_saved(copy, 100)
    assert not backups.autosave_newer(102, 90, 100)
    assert not backups.autosave_newer(101, 100, 90)
    assert backups.autosave_newer(103, 100, 90)
    assert backups.unsaved_offer([copy], 102 + 24 * 60 * 60, []) == copy
    assert backups.last_session_of({"session": {"pid": True}})["pid"] == 0


def test_autosaves_for_one_process_newest_first(tmp_path):
    for name, when in (("a_41", 100), ("b_41", 200), ("c_42", 300)):
        path = tmp_path / f"{name}_autosave.blend"
        path.touch()
        os.utime(path, (when, when))
    rows = backups.autosaves(str(tmp_path), 41)
    assert [Path(path).name for path, _ in rows] == ["b_41_autosave.blend", "a_41_autosave.blend"]
    assert not backups.is_stand_in(str(tmp_path / "real.blend"), "", str(tmp_path))


def test_crash_window_includes_both_ends_and_picks_the_latest(tmp_path):
    # For work at 102, allow two seconds before it and 10 after.
    # Looking back 10 seconds from 110, allow two seconds after it. Both give [100, 112].
    for when, expected in ((99, None), (100, 100), (105, 105), (112, 112), (113, 112)):
        path = tmp_path / f"{when}.crash.txt"
        path.touch()
        os.utime(path, (when, when))
        assert backups.crash_time(str(tmp_path), after=102, within=10) == expected
        last = backups.latest_crash(str(tmp_path), now=110, within=10)
        assert (last[1] if last else None) == expected


def test_recovery_reports_the_number_of_jobs_in_the_copy(tmp_path):
    path = tmp_path / "queue.json"
    for jid in ("a", "b"):
        queue.edit(str(path), lambda data: queue.add(data, {"id": jid}))
    path.write_bytes(b'{"jobs":[')
    assert len(queue.read(str(path))["jobs"]) == 2
    assert "2 jobs" in queue.take_note(str(path))


def test_no_queue_edit_when_even_the_damaged_file_cannot_be_kept(tmp_path, monkeypatch):
    path = tmp_path / "queue.json"
    path.write_bytes(b'{"jobs":[')

    def refuse(src, dst):
        raise PermissionError("cannot keep the old file")

    monkeypatch.setattr(queue.shutil, "copyfile", refuse)
    with pytest.raises(queue.Busy):
        queue.edit(str(path), lambda data: queue.add(data, {"id": "new"}))
    assert path.read_bytes() == b'{"jobs":['
    assert not (tmp_path / "queue.json.bak").exists()


def test_updating_a_job_keeps_its_place_and_moving_to_the_top_works():
    data = queue.empty()
    for jid in ("a", "b", "c"):
        queue.add(data, {"id": jid})
    queue.add(data, {"id": "b", "label": "changed"})
    assert data["jobs"][1]["label"] == "changed" and data["jobs"][1]["progress"] == 0
    assert queue.move(data, "b", -1)
    assert not queue.move_among(data, "c", 1, {"b", "c"})
    assert [job["id"] for job in data["jobs"]] == ["b", "a", "c"]


def test_a_start_reservation_lasts_two_minutes():
    data = queue.empty()

    def alive(pid, folder):
        return True

    assert not queue.claim_start(data, 10, "pc", 100, alive)
    assert queue.claim_start(data, 20, "pc", 100 + 119, alive)
    assert not queue.claim_start(data, 20, "pc", 100 + 120, alive)
    queue.end_start(data, 20)
    data["run"] = {"pid": 30}
    assert not queue.claim_start(data, 20, "pc", 300, alive, after_run=True)


def test_importing_an_old_queue_does_not_resurrect_a_removed_job():
    data = queue.empty()
    jobs = [{"id": "old", "status": "RUNNING"}, {"id": "next", "status": "WAITING"}]
    assert queue.move_in(data, jobs, "one.blend", "One") == 2
    assert [j["status"] for j in data["jobs"]] == ["STOPPED", "WAITING"]
    queue.remove(data, {"old"})
    assert queue.move_in(data, jobs, "one.blend", "One") == 0
    assert [j["id"] for j in data["jobs"]] == ["next"]


def test_only_selected_jobs_change_copy_and_the_renderer_keeps_its_own():
    data = queue.empty()
    for state in ("WAITING", "STOPPED", "FAILED", "RUNNING"):
        queue.add(data, {"id": state, "status": state, "project": "one.blend", "blend": state + ".blend"})
    gone = queue.point_at(data, "one.blend", "new.blend", ids={"STOPPED", "FAILED"})
    assert gone == {"STOPPED.blend", "FAILED.blend"}
    assert queue.unused_copies(data, gone | {"RUNNING.blend", "WAITING.blend", "new.blend"}) == gone


def test_memory_warning_uses_the_shortfall():
    assert queue.memory_words(512, 512) == ""
    # 256 / 1024 = 0.25 (round to even), 1280 / 1024 = 1.25, 8192 / 1024 = 8.
    for extra, amount in ((256, "0.2"), (1280, "1.2"), (8192, "8")):
        assert f"about {amount} GB more" in queue.memory_words(1024 + extra, 1024)
