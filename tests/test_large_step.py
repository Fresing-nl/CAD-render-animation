"""1055a – large STEP imports and revisions."""
import os

from fresing_render.importer import step_reader as reader


def test_helpers_leave_room_for_the_reader_and_desktop(monkeypatch):
    monkeypatch.delenv("FRESING_IMPORT_WORKERS", raising=False)
    monkeypatch.setattr(os, "process_cpu_count", lambda: 24, raising=False)
    size = 206_000_000
    monkeypatch.setattr(reader, "_free_memory", lambda: 8 * 2**30)
    assert 2 <= reader.worker_count(size) <= 6
    monkeypatch.setattr(reader, "_free_memory", lambda: 5 * 2**30)
    assert reader.worker_count(size) == 0
    monkeypatch.setattr(reader, "_free_memory", lambda: None)
    assert reader.worker_count(size) <= 4
    monkeypatch.setattr(reader, "_free_memory", lambda: 32 * 2**30)
    assert reader.worker_count(size) <= 12
