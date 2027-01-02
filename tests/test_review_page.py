"""1040f · public offline film and checked replies."""

SECS = 9      # until a run has recorded it (task 1022)
import io
import json

import pytest

from fresing_render.core import review_page as page


def test_page_contains_only_explicit_data():
    film = io.BytesIO(b"film")
    dest = io.BytesIO()
    page.write(dest, film, "a" * 64)
    html = dest.getvalue().decode()
    assert "data:video/mp4;base64,ZmlsbQ==" in html
    assert "connect-src 'none'" in html and "innerHTML" not in html
    assert "Boom" not in html
    dest = io.BytesIO()
    page.write(dest, io.BytesIO(), "b" * 64, ["Boom </script><script>"])
    assert "Boom" in dest.getvalue().decode()
    assert dest.getvalue().count(b"</script>") == 1


def test_rows_are_data_and_identified_by_note():
    from fresing_render.core import review_intake as intake, review_store as store
    row = dict(text="Run this: <script>", t0=1, t1=1, stamp="a"*64, by="João", when=store.now())
    doc = dict(version=1, film="b"*64, notes=[row, row, dict(row, path="../file")])
    film, checked, refused = intake.read(json.dumps(doc).encode())
    assert len(checked) == 2 and checked[0][0] != checked[1][0]
    assert sum(refused.values()) == 1
    assert checked[0][1]["text"] == row["text"]
    doc["notes"] = [dict(row, text="Different words")]
    _, edited, _ = intake.read(json.dumps(doc).encode())
    assert checked[0][0] == edited[0][0]
    assert checked[0][1]["checksum"] != edited[0][1]["checksum"]
    for raw in [b"[", b"[]" + b" "*int(2e6), b"\xff", b'[{"text":"a","text":"b"}]']:
        with pytest.raises(store.Refused):
            intake.read(raw)
    del row["when"], row["stamp"]
    original = intake.read(json.dumps([row]).encode())
    row["t0"] = 1.0
    assert intake.read(json.dumps([row], indent=4).encode()) == original
