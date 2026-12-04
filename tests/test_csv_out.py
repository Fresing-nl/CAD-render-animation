"""Task 0522 (user tests F8): every CSV the app writes follows Windows' list separator – ";" with "," as the decimal
sign on a Dutch Excel, "," elsewhere (no Blender)."""

from __future__ import annotations

import csv
import io
import time

import pytest

from fresing_render.core import csv_out
from fresing_render.core import weld_symbols as W


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    monkeypatch.delenv(csv_out.ENV, raising=False)
    csv_out.forget()
    yield
    csv_out.forget()


def test_linux_and_a_failure_write_commas():
    assert csv_out.separator("linux") == ","
    assert csv_out.separator("win32", read=lambda: "") == ","          # nothing read: the safe default

    def broken():
        raise OSError("no kernel32")
    assert csv_out.separator("win32", read=broken) == ","


def test_a_dutch_windows_gives_semicolons_and_decimal_commas():
    """GetLocaleInfoEx(LOCALE_SLIST) is ";" on nl-NL / de-DE; mocked here, read for real by the Windows CI job."""
    sep = csv_out.separator("win32", read=lambda: ";")
    assert sep == ";" and csv_out.decimal(sep) == ","
    assert csv_out.number(12.5, sep=sep) == "12,5" and csv_out.number(3, sep=sep) == "3"
    assert csv_out.number(1.0, 2, sep=sep) == "1,00" and csv_out.number("a 5", sep=sep) == "a 5"
    text = csv_out.text([["name", "seconds"], ["crane; boom", 12.5]], sep)
    assert text == 'name;seconds\r\n"crane; boom";12,5\r\n'
    assert list(csv.reader(io.StringIO(text), delimiter=";")) == [["name", "seconds"], ["crane; boom", "12,5"]]


def test_an_english_windows_keeps_commas_and_points():
    sep = csv_out.separator("win32", read=lambda: ",")
    assert sep == "," and csv_out.decimal(sep) == "." and csv_out.number(12.5, sep=sep) == "12.5"


def test_odd_separators_fall_back_to_a_comma():
    for bad in ("ab", "1", ".", '"', " ", "\n", "x"):
        assert csv_out.separator("win32", read=lambda b=bad: b) == ",", bad
    assert csv_out.separator("win32", read=lambda: "|") == "|"
    assert csv_out.separator("win32", read=lambda: "\t") == "\t"


def test_the_setting_overrides_and_bools_stay_words(monkeypatch):
    monkeypatch.setenv(csv_out.ENV, ";")
    assert csv_out.separator("linux") == ";"
    monkeypatch.setenv(csv_out.ENV, "abc")
    assert csv_out.separator("linux") == ","
    assert csv_out.number(True, sep=";") == "True" and csv_out.number(None, sep=";") == ""


def test_windows_is_read_once_and_cached(monkeypatch):
    calls = []
    monkeypatch.setattr(csv_out, "_windows_separator", lambda: calls.append(1) or ";")
    monkeypatch.setattr(csv_out.sys, "platform", "win32")
    assert csv_out.separator() == ";" and csv_out.separator() == ";"
    assert calls == [1]


def test_the_file_has_a_byte_order_mark(tmp_path):
    p = csv_out.write(str(tmp_path / "x.csv"), [["ø", 1.5]], ";")
    raw = open(p, "rb").read()
    assert raw.startswith(b"\xef\xbb\xbf") and raw.endswith(b"\r\n") and "ø;1,5".encode() in raw


def _weld():
    return W.Weld(number=1, name="W1", part_a="=PLATE", part_b="RIB", seams=[W.Seam("FILLET", 0.1234)])


def test_the_weld_list_uses_the_windows_separator(monkeypatch):
    """The weld list's CSV (Export CSV… in its window) – the one CSV a user writes today."""
    ws = [_weld()]
    monkeypatch.setattr(csv_out, "_windows_separator", lambda: ";")
    monkeypatch.setattr(csv_out.sys, "platform", "win32")
    text = W.to_csv(ws)
    head = text.splitlines()[0]
    assert head == ";".join(W.COLUMNS)
    rows = list(csv.reader(io.StringIO(text), delimiter=";"))
    assert all(len(r) == len(W.COLUMNS) for r in rows) and rows[1][2] == "'=PLATE"     # still no formula
    assert W.to_csv(ws, ",").splitlines()[0] == ",".join(W.COLUMNS)


def test_the_stress_table_uses_it_too():
    from fresing_render.pccheck import core
    run = core.Run(app_version="0.2.1", mode="stress", date=time.strftime("%Y-%m-%d"))
    assert core.stress_csv(run, ";").splitlines()[0] == ";".join(core.TABLE_COLUMNS)


def test_the_users_own_decimal_symbol_wins_unless_it_clashes():
    """Found by the independent review: a ";" list with a "." decimal (a common override) must keep "."."""
    assert csv_out.decimal(";", "win32", read=lambda: ".") == "."
    assert csv_out.decimal(";", "win32", read=lambda: ",") == ","
    assert csv_out.decimal(",", "win32", read=lambda: ",") == "."       # the same as the separator: the guess
    assert csv_out.decimal(";", "win32", read=lambda: "") == ","
    assert csv_out.decimal(";", "linux") == ","


def test_a_long_windows_separator_takes_its_first_character_and_numpy_floats_are_numbers():
    import numpy as np
    assert csv_out.separator("win32", read=lambda: ";;") == ";"
    assert csv_out.number(np.float32(12.5), sep=";") == "12,5"
    assert csv_out.text([[np.float32(1.5), np.int64(3)]], ";") == "1,5;3\r\n"
