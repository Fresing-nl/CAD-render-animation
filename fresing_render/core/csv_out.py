"""CSV files for a spreadsheet in the user's own language (task 0522, user tests F8) – no Blender.

Excel opens a ``.csv`` by double-click with **Windows' list separator** (Control Panel > Region > Additional settings >
List separator): "," on an English Windows, ";" on a Dutch or German one, where "," is the decimal sign. A file with the
other separator opens as one long column. Every CSV the app writes goes through ``text`` / ``write`` here:

* ``separator()`` – Windows: ``GetLocaleInfoEx(LOCALE_NAME_USER_DEFAULT, LOCALE_SLIST)``; elsewhere (Linux, a failure)
  ",". ``FRESING_CSV_SEPARATOR`` (one character) overrides it (tests, a user who wants another).
* ``decimal()`` – Windows: the user's decimal symbol (``LOCALE_SDECIMAL``) when it differs from the separator; else
  "," when the separator is ";" (a Dutch Excel reads 12,5), else ".".
* ``number(x, digits)`` – a number written with that decimal sign; text stays text.
* The file is UTF-8 with a byte-order mark (Excel then reads ø, µ, – right) and Windows line ends.
"""

from __future__ import annotations

import csv
import io
import numbers
import os
import re
import sys

ENV = "FRESING_CSV_SEPARATOR"
DEFAULT = ","
LOCALE_SLIST = 0x0000000C            # winnls.h: the list separator
LOCALE_SDECIMAL = 0x0000000E         # winnls.h: the decimal sign
_CACHE: dict = {}


def _windows_value(what: int) -> str:
    """One of the user's Region settings (with the user's own overrides) – "" when it cannot be read."""
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    fn = kernel32.GetLocaleInfoEx
    fn.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.LPWSTR, ctypes.c_int)
    fn.restype = ctypes.c_int
    buf = ctypes.create_unicode_buffer(16)
    n = fn(None, what, buf, len(buf))             # None = LOCALE_NAME_USER_DEFAULT
    return buf.value if n > 0 else ""


def _windows_separator() -> str:
    """Windows' list separator for the user's locale ("" when it cannot be read)."""
    return _windows_value(LOCALE_SLIST)


def _windows_decimal() -> str:
    return _windows_value(LOCALE_SDECIMAL)


def usable(sep: str) -> bool:
    """One character a CSV can split on: not a letter, digit, quote, dot, space or line end."""
    if not isinstance(sep, str) or len(sep) != 1:
        return False
    return sep == "\t" or (sep.isprintable() and not sep.isalnum() and sep not in "\"'. ")


def separator(platform: str | None = None, read=None) -> str:
    """The list separator to write with (see the module text). ``platform`` / ``read`` for tests."""
    env = os.environ.get(ENV, "")
    if env:
        return env if usable(env) else DEFAULT
    platform = sys.platform if platform is None else platform
    if not platform.startswith("win"):
        return DEFAULT
    if read is None:
        if "win" not in _CACHE:
            try:
                _CACHE["win"] = _windows_separator()
            except Exception:  # noqa: BLE001 - never stop a file being written
                _CACHE["win"] = ""
        sep = _CACHE["win"]
    else:
        try:
            sep = read()
        except Exception:  # noqa: BLE001
            sep = ""
    sep = sep or ""
    if len(sep) > 1 and sep.strip():                # Windows allows up to 4 characters: Excel splits on the first
        sep = sep.strip()[:1]
    return sep if usable(sep) else DEFAULT


def decimal(sep: str | None = None, platform: str | None = None, read=None) -> str:
    """The decimal sign to write with ``sep``: on Windows the user's own (Region > Decimal symbol) when it differs from
    the separator; else "," with ";" (the Dutch / German Excel) and "." otherwise."""
    sep = separator() if sep is None else sep
    guess = "," if sep == ";" else "."
    platform = sys.platform if platform is None else platform
    if os.environ.get(ENV) or not platform.startswith("win"):
        return guess
    if read is None:
        if "dec" not in _CACHE:
            try:
                _CACHE["dec"] = _windows_decimal()
            except Exception:  # noqa: BLE001
                _CACHE["dec"] = ""
        dec = _CACHE["dec"]
    else:
        try:
            dec = read()
        except Exception:  # noqa: BLE001
            dec = ""
    return dec if dec in (".", ",") and dec != sep else guess


def number(x, digits: int | None = None, sep: str | None = None) -> str:
    """``x`` as a cell: a number with the decimal sign of ``sep`` (``digits`` after it, or as Python writes it);
    anything else as text."""
    if isinstance(x, bool) or not isinstance(x, numbers.Real):
        return "" if x is None else str(x)
    if not isinstance(x, (int, float)):           # NumPy's float32 and friends
        x = float(x) if not isinstance(x, numbers.Integral) else int(x)
    t = (f"{x:.{digits}f}" if digits is not None else repr(x) if isinstance(x, float) else str(x))
    return t.replace(".", decimal(sep)) if isinstance(x, float) or digits else t


_NUMBER_LIKE = re.compile(r"^[+-]?\d[\d.,/:\- ]*$")


def safe_cell(t) -> str:
    """A TEXT cell (a part's name, a file, a group) that a spreadsheet cannot misread (task 0711): one starting with
    = + - @ (or a tab / line end) would run as a formula (``=HYPERLINK(...)``, "#NAME?" for "-M12 nut"), "3-1" would
    become a date and "00123" the number 123. Such a cell gets a ' in front (OWASP's rule). Numbers are never passed
    through here."""
    t = "" if t is None else str(t)
    if not t:
        return t
    if t[0] in "=+-@\t\r\n":
        return "'" + t
    if _NUMBER_LIKE.match(t) and (t[0] == "0" and len(t) > 1 or not t.isdigit()):
        return "'" + t
    return t


def text(rows, sep: str | None = None) -> str:
    """The rows (lists of cells; numbers go through ``number``) as CSV text, Windows line ends."""
    sep = separator() if sep is None else sep
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=sep, lineterminator="\r\n")
    for r in rows:
        w.writerow([number(c, sep=sep) if isinstance(c, numbers.Real) and not isinstance(c, bool) else
                    ("" if c is None else str(c)) for c in r])
    return buf.getvalue()


def write(path: str, rows, sep: str | None = None) -> str:
    """Write ``rows`` to ``path`` (UTF-8 with a byte-order mark, so Excel reads the symbols right)."""
    return save(path, text(rows, sep))


def save(path: str, words: str) -> str:
    """CSV text into ``path``, whole or not at all: an older list stays when it is refused (task 0849)."""
    from .picture_file import write_whole
    return write_whole(path, words.encode("utf-8-sig"))


def forget() -> None:
    """Read Windows' setting again at the next file (tests)."""
    _CACHE.clear()
