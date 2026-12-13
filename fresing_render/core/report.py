"""Send a report (study 0673, PROTOTYPE on the task branch – never merged): the report a tester reads in full and
sends himself, with no server of Fresing's.

No Blender and no network here: this file imports no network library (``tests/test_report_0673.py`` checks it, as
``tests/test_usage.py`` does for the usage tracker). Taken over from study 0288's prototype (branch
``task/0288-study-feedback-data``): the buckets and the scrubbing; new in 0673: the app's own log (``Log``), Blender's
crash file (``crash_files`` / ``strip_crash``), the backups line, the Learning hub's tester results, a screenshot and
the project as ticked extras, and the zip + short e-mail draft (``bundle``, ``mailto``).

Three rules:

1. **Only the app's own words leave the PC as they are** – version numbers, function ids, operator ids, the app's own
   file names in a trace. Everything else that is free text goes through ``scrub``.
2. **Numbers in buckets**: processor family, cores in steps, memory to the usual size, graphics card family.
3. **Free text is scrubbed**: e-mail addresses, paths, then every name the app knows on this PC (``secrets``: the
   Windows user, the computer, the open project's file name and its part names), then quoted text that is not one of
   the app's own words. ``leaks`` looks for what is left; the tests want nothing.

The tester's OWN words (the note) are kept as typed – he sees them in the window and wrote them to be read – but are
also scrubbed against the known names, so a part name typed by habit still comes out as <name>.
"""

from __future__ import annotations

import datetime
import io
import json
import os
import re
import time
import zipfile

REPORT_VERSION = 1
LOG_NAME = "fresing_log.txt"           # the app's own log in Blender's config folder (prototype: ``Log``)
LOG_KEEP = 400_000                     # bytes kept: the file is cut to its newer half when it grows past this
TAIL_LINES = 60                        # lines of the log in a report
ERRORS_KEPT = 5                        # Python errors in a report
CRASH_NAMES = re.compile(r"(?i)^(?:blender|.+)\.crash\.txt$")
MAIL_BODY_MAX = 1500                   # characters of a mailto: body (short on purpose: Windows mail programs differ)


# ---------------------------------------------------------------------------------------------------------------------
# buckets (from 0288): a number that helps a decision, never one that tells this PC apart

CORE_BUCKETS = [(4, "1–4"), (8, "5–8"), (16, "9–16"), (32, "17–32"), (64, "33–64")]
RAM_SIZES = [8, 16, 32, 64, 128, 256]
WINDOWS_BUILDS = {19045: "Windows 10 22H2", 22000: "Windows 11 21H2", 22621: "Windows 11 22H2",
                  22631: "Windows 11 23H2", 26100: "Windows 11 24H2", 26200: "Windows 11 25H2"}


def bucket_cores(n) -> str:
    try:
        n = float(n)
    except (TypeError, ValueError):
        return "unknown"
    for top, name in CORE_BUCKETS:
        if n <= top:
            return name
    return "over 64"


def bucket_ram(gb) -> str:
    try:
        gb = float(gb)
    except (TypeError, ValueError):
        return "unknown"
    for size in RAM_SIZES:
        if gb <= size * 1.02:
            return f"{size} GB"
    return "over 256 GB"


def gpu_family(name: str) -> str:
    """'NVIDIA GeForce RTX 3090' -> 'NVIDIA RTX 30-series'."""
    n = " ".join(str(name or "").replace("(R)", "").replace("(TM)", "").split())
    low = n.lower()
    if not n or low in ("-", "none", "?") or "no gpu" in low or low == "cpu":
        return "none"
    m = re.search(r"\b(RTX|GTX)\s*(\d{2})\d{2}", n, re.I)
    if "nvidia" in low or m:
        if m:
            return f"NVIDIA {m.group(1).upper()} {m.group(2)}-series"
        if re.search(r"\bRTX\s*A\d|quadro|\bA\d{3,4}\b", n, re.I):
            return "NVIDIA workstation"
        return "NVIDIA other"
    if "radeon" in low or "amd" in low:
        m = re.search(r"\bRX\s*(\d)\d{3}", n, re.I)
        return f"AMD RX {m.group(1)}000-series" if m else "AMD other"
    if "intel" in low:
        m = re.search(r"\bArc\s*([ABC])\d", n, re.I)
        return f"Intel Arc {m.group(1).upper()}-series" if m else "Intel built-in"
    return "other"


def cpu_family(name: str) -> str:
    """'AMD Ryzen 9 5900X 12-Core Processor' -> 'AMD Ryzen 9'."""
    n = " ".join(str(name or "").replace("(R)", "").replace("(TM)", "").split())
    for pat, out in ((r"Threadripper", "AMD Threadripper"), (r"EPYC", "AMD EPYC"), (r"Ryzen\s*(\d)", "AMD Ryzen {}"),
                     (r"Core\s*Ultra\s*(\d)", "Intel Core Ultra {}"), (r"Core\s*i(\d)|\bi(\d)-\d{4,5}", "Intel Core i{}"),
                     (r"Xeon", "Intel Xeon")):
        m = re.search(pat, n, re.I)
        if m:
            return out.format(next((g for g in m.groups() if g), ""))
    low = n.lower()
    return "AMD other" if "amd" in low else "Intel other" if "intel" in low else "other"


def windows_name(os_text: str) -> str:
    """'Windows-10-10.0.26100-SP0' -> 'Windows 11 24H2' (Windows 11 still says 10 in its version number)."""
    m = re.search(r"10\.0\.(\d{5})", str(os_text or ""))
    if not m:
        low = str(os_text).lower()
        return "Windows (unknown build)" if "windows" in low else "Linux" if "linux" in low else "other"
    build = int(m.group(1))
    known = [b for b in WINDOWS_BUILDS if b <= build]
    return WINDOWS_BUILDS[max(known)] if known else "Windows 10 (older)"


# ---------------------------------------------------------------------------------------------------------------------
# scrubbing (0288's rules; the path pattern is the PC check's)

_PATH = re.compile(r"""(?:[A-Za-z]:[\\/]|\\\\|~[\\/]|(?<![\w.])/(?=[\w.~-]))
                       [^'"<>|\r\n]*[\\/]
                       (?:[^\\/'"<>|\r\n]{0,80}?\.[A-Za-z0-9]{1,5}\b|[^\s\\/'"<>|,;()]*)""", re.X)
_OWN_WORD = re.compile(r"^(?:fr_[\w.]{1,40}|FR [\w ]{1,30}|fresing\.[a-z_]{2,40}|[a-z]+(?:_[a-z0-9]+){1,4})$")
_QUOTED = re.compile(r"(?<![A-Za-z])(['\"])(.*?)\1(?![A-Za-z])")     # an apostrophe (it's, timer's) is no quote
_FRAME = re.compile(r'^(\s*)File "([^"]+)", line (\d+), in (\S+)\s*$')
_OWN_FILE = re.compile(r"[\\/](fresing_render[\\/].+)$")
_BLENDER_FILE = re.compile(r"[\\/]scripts[\\/](modules|startup|addons_core)[\\/](.+)$")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_WINUSER = re.compile(r"(?i)\\Users\\[^\\\s]+")
PLACEHOLDERS = ("<path>", "<name>", "<text>", "<e-mail>", "<other file>")


def scrub(text: str, secrets=(), quotes: bool = True) -> str:
    """One piece of free text: e-mail -> <e-mail>, paths -> <path>, known names -> <name>, quoted text that is not
    the app's own word -> '<text>' (``quotes=False`` keeps quotes: the tester's own note)."""
    text = _EMAIL.sub("<e-mail>", str(text or ""))
    text = _PATH.sub("<path>", text)
    for s in sorted({str(x) for x in secrets if x and len(str(x)) >= 3}, key=len, reverse=True):
        text = re.sub(re.escape(s), "<name>", text, flags=re.I)
    if not quotes:
        return text

    def quoted(m):
        inner = m.group(2)
        if inner in PLACEHOLDERS or _OWN_WORD.match(inner):
            return m.group(0)
        return f"{m.group(1)}<text>{m.group(1)}"
    return _QUOTED.sub(quoted, text)


def strip_trace(trace: str, secrets=()) -> str:
    """A Python traceback with nothing of the user's left in it (0288's rules): the app's own frames keep their place
    from ``fresing_render/`` on and their source line, Blender's own become ``blender:/…``, any other file becomes
    ``<other file>`` without its source line; message lines are scrubbed."""
    out = []
    keep_next = skip_next = False
    for raw in str(trace or "").splitlines():
        m = _FRAME.match(raw)
        if m:
            indent, path, line, func = m.groups()
            own = _OWN_FILE.search(path)
            if own:
                out.append(f'{indent}File "{own.group(1).replace(chr(92), "/")}", line {line}, in {func}')
                keep_next = True
            else:
                bl = _BLENDER_FILE.search(path)
                where = f"blender:/{bl.group(1)}/{bl.group(2).replace(chr(92), '/')}" if bl else "<other file>"
                out.append(f'{indent}File "{where}", line {line}, in {func}')
                keep_next, skip_next = bool(bl), not bl
            continue
        if skip_next and raw.startswith("    "):
            skip_next = False
            continue
        skip_next = False
        if keep_next and raw.startswith("    ") and not raw.lstrip().startswith(("File ", "^", "~")):
            out.append("    " + scrub(raw.strip(), secrets))
            keep_next = False
            continue
        keep_next = False
        if raw.strip() and set(raw.strip()) <= set("^~ "):
            continue
        out.append(scrub(raw, secrets) if raw.strip() else raw)
    return "\n".join(out)


def leaks(text: str, secrets=()) -> list:
    """What would identify the user, his PC or his work, still found in ``text`` (the tests want [])."""
    found = []
    low = str(text).lower()
    for s in secrets:
        if s and len(str(s)) >= 3 and str(s).lower() in low:
            found.append(f"name: {s}")
    for pat, what in ((r"(?<![A-Za-z])[A-Za-z]:[\\/]", "drive path"), (r"\\\\[\w.-]+\\", "network path"),
                      (r"(?<![\w<:])/(?:home|Users|mnt|tmp|root)/", "home path"), (_EMAIL.pattern, "e-mail"),
                      (_WINUSER.pattern, "user folder")):
        for m in re.finditer(pat, str(text)):
            found.append(f"{what}: {m.group(0)}")
    return found


def secrets_here(project_path: str = "", names=()) -> list:
    """The names this PC knows that must never leave it: the Windows user, the computer, the home folder's name, the
    open project's file name (with and without .blend) and the names handed in (parts, objects, collections)."""
    out = []
    for key in ("USERNAME", "USER", "COMPUTERNAME", "USERDOMAIN", "LOGNAME"):
        v = os.environ.get(key, "")
        if v:
            out.append(v)
    try:
        import platform
        out.append(platform.node())
    except Exception:  # noqa: BLE001
        pass
    home = os.path.basename(os.path.expanduser("~").rstrip("\\/"))
    if home:
        out.append(home)
    if project_path:
        base = os.path.basename(project_path)
        out += [base, os.path.splitext(base)[0]]
        out.append(os.path.basename(os.path.dirname(project_path)))
    out += [str(n) for n in names]
    # the app's own words are no secret ("root" as a user name would wipe "root" out of every trace)
    common = {"root", "user", "admin", "blender", "fresing", "fresing render", "scene", "camera", "cube", "light",
              "collection", "untitled", "default", "test", "model"}
    seen, keep = set(), []
    for s in out:
        s = str(s).strip()
        if len(s) >= 3 and s.lower() not in common and s.lower() not in seen:
            seen.add(s.lower())
            keep.append(s)
    return keep


# ---------------------------------------------------------------------------------------------------------------------
# the app's own log: what Blender prints on a console nobody sees (Windows starts the app without one)

class Log(io.TextIOBase):
    """A tee for ``sys.stdout`` / ``sys.stderr``: everything still goes where it went, and also into one small file
    (``<config>/fresing_log.txt``), each line with the time. Blender prints a Python error of an operator, a handler,
    a timer or a panel's draw through ``sys.stderr`` (measured in Blender 5.2.3, study 0673), so they land here.
    The file is cut to its newer half past ``LOG_KEEP`` bytes. A write that fails is dropped: the log never stops
    the app."""

    def __init__(self, orig, path: str, tag: str = ""):
        super().__init__()
        self.orig, self.path, self.tag = orig, path, tag
        self._part = ""

    def write(self, s):
        try:
            n = self.orig.write(s) if self.orig is not None else len(s)
        except Exception:  # noqa: BLE001
            n = len(s)
        try:
            self._part += s
            if "\n" in self._part:
                lines, self._part = self._part.rsplit("\n", 1)
                stamp = time.strftime("%H:%M:%S")
                with open(self.path, "a", encoding="utf-8", errors="replace") as fh:
                    for ln in lines.split("\n"):
                        fh.write(f"{stamp} {self.tag}{ln}\n")
                if os.path.getsize(self.path) > LOG_KEEP:
                    cut(self.path)
        except Exception:  # noqa: BLE001
            pass
        return n

    def flush(self):
        try:
            if self.orig is not None:
                self.orig.flush()
        except Exception:  # noqa: BLE001
            pass

    def isatty(self):
        return False

    @property
    def encoding(self):
        return getattr(self.orig, "encoding", "utf-8")


def cut(path: str) -> None:
    """Keep the newer half of the log (whole lines)."""
    with open(path, "rb") as fh:
        data = fh.read()
    data = data[len(data) // 2:]
    nl = data.find(b"\n")
    data = data[nl + 1:] if nl >= 0 else data
    tmp = path + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
    os.replace(tmp, path)


def start_marker(path: str, version: str) -> None:
    """A line at each start: the report's log then says which start an error belongs to."""
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%H:%M:%S')} ==== Fresing Render {version} started "
                     f"{datetime.date.today().isoformat()} ====\n")
    except OSError:
        pass


def read_log(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


_TB_START = re.compile(r"^(?:\d\d:\d\d:\d\d \S*)?(?:Error: Python: )?Traceback \(most recent call last\):")
_STAMP = re.compile(r"^\d\d:\d\d:\d\d (?:[EO] )?")


def errors_in(log: str, keep: int = ERRORS_KEPT) -> list:
    """The Python errors in the log, newest last: [(time, traceback text)]. A traceback runs from its 'Traceback'
    line to the first line that is not indented and not 'File …' (the error line itself)."""
    out, cur, when = [], None, ""
    for raw in log.splitlines():
        line = _STAMP.sub("", raw, count=1)
        if "Traceback (most recent call last):" in line:
            if cur:
                out.append((when, "\n".join(cur)))
            cur, when = ["Traceback (most recent call last):"], raw[:8]
            continue
        if cur is None:
            continue
        if line.startswith((" ", "\t")):
            cur.append(line)
            continue
        cur.append(line)                                     # the error line: 'KeyError: ...'
        out.append((when, "\n".join(cur)))
        cur = None
    if cur:
        out.append((when, "\n".join(cur)))
    # the same error twice in a row (stderr + the operator report) counts once
    dedup = []
    for w, t in out:
        if dedup and dedup[-1][1].splitlines()[-1] == t.splitlines()[-1] and dedup[-1][0] == w:
            continue
        dedup.append((w, t))
    return dedup[-keep:]


def tail(log: str, n: int = TAIL_LINES) -> list:
    return log.splitlines()[-n:]


# ---------------------------------------------------------------------------------------------------------------------
# Blender's crash file

def crash_files(folders, since: float = 0.0) -> list:
    """Blender's crash files newer than ``since`` (seconds, epoch), newest first: ``blender.crash.txt`` or
    ``<project>.crash.txt`` in Blender's temporary folder (Blender 5.2 manual, "Troubleshooting > Crashes")."""
    found = []
    for d in folders:
        try:
            names = os.listdir(d)
        except OSError:
            continue
        for name in names:
            if CRASH_NAMES.match(name):
                p = os.path.join(d, name)
                try:
                    t = os.path.getmtime(p)
                except OSError:
                    continue
                if t > since:
                    found.append((t, p))
    return [p for _t, p in sorted(found, reverse=True)]


def strip_crash(text: str, secrets=(), keep: int = 40) -> str:
    """A crash file with nothing of the user's: its version line, the first ``keep`` lines of the backtrace with every
    folder taken off (module + function + offset stay: Blender's and the drivers' own names), the list of loaded
    modules left out (folders of the PC), and the Python backtrace with the app's own frames kept and any other file
    as ``<other file>``. Measured on Linux (Blender 5.2.3, study 0673): ``/tmp/blender.crash.txt``, Python frames as
    ``File "…", line 548 in string_at`` (no comma). The file's name (the project's) is never quoted."""
    out, py, modules = [], False, False
    n = 0
    for raw in str(text or "").splitlines():
        if raw.startswith("# Python backtrace"):
            py, modules = True, False
            out.append(raw)
            continue
        if py:
            m = re.match(r'^\s*File "([^"]+)", line (\d+),? in (\S+)', raw)
            if m:
                own = _OWN_FILE.search(m.group(1))
                bl = _BLENDER_FILE.search(m.group(1)) or re.search(r"[\\/](python[\\/]lib[\\/].+)$", m.group(1))
                where = (own.group(1) if own else f"blender:/{bl.group(bl.lastindex)}" if bl else "<other file>")
                out.append(f'  File "{where.replace(chr(92), "/")}", line {m.group(2)}, in {m.group(3)}')
            elif raw.strip():
                out.append(scrub(raw, secrets))
            continue
        if raw.strip().lower().startswith("loaded modules"):
            modules = True
            out.append("Loaded modules: (left out – they name folders of this PC)")
            continue
        if modules:
            continue
        if raw.startswith("#"):
            out.append(scrub(raw, secrets))
            continue
        if n < keep and raw.strip():
            line = re.sub(r"(?:[A-Za-z]:)?(?:[\\/][^\s\\/()\[\]]+)*[\\/]", "", raw)   # folders off, file names stay
            out.append(scrub(line, secrets))
            n += 1
    return "\n".join(out)


# ---------------------------------------------------------------------------------------------------------------------
# the report

PARTS = (
    # key, the tick's words in the window, ticked at the start
    ("pc", "The app and the PC (version, kind of processor, memory, graphics card)", True),
    ("errors", "The last errors of the app (folders, file and part names taken out)", True),
    ("crash", "The last crash of Blender, if there was one since the app last started cleanly", True),
    ("log", "The end of the app's log (the last 60 lines, names taken out)", True),
    ("backups", "Whether backups are on and when the last one was made", True),
    ("pccheck", "The result of the last PC check", True),
    ("hub", "Your OK / Problem marks of the Learning hub", True),
    ("screenshot", "A picture of the Fresing Render window as it is now (you see it first)", False),
    ("project", "The open project itself (only if it holds nothing confidential)", False),
)
NEVER = ("Never in a report unless you tick it: your project, a picture of your screen. Never at all: your name, "
         "your company's name, your computer's name, folders, file and part names (they are replaced by <path> and "
         "<name>).")


def report_text(info: dict, ticks: dict, secrets=()) -> str:
    """The text of the report – exactly what the window shows and what Copy / the zip / the e-mail hand on.

    ``info``: version, blender, pc {os, cpu, cores, ram_gb, gpu, driver}, note, log (text), crash (text, when),
    backups (one line), pccheck (text block), hub (Copy results text), made (date), screenshot / project (file names
    in the zip)."""
    on = lambda k: bool(ticks.get(k, True))          # noqa: E731
    rows = [f"Fresing Render – report (version {REPORT_VERSION})" + (f" – made {info['made']}" if info.get("made") else ""),
            "This is everything this report holds. Nothing has been sent: you decide what to do with it.", ""]
    note = str(info.get("note") or "").strip()
    rows += ["== What happened (your words)", scrub(note, secrets, quotes=False) if note else "(nothing written)", ""]
    if on("pc"):
        pc = info.get("pc") or {}
        rows += ["== The app and the PC",
                 f"Fresing Render {info.get('version', '?')}, Blender {info.get('blender', '?')}",
                 f"{windows_name(pc.get('os'))}; processor {cpu_family(pc.get('cpu'))}, {bucket_cores(pc.get('cores'))}"
                 f" cores; memory {bucket_ram(pc.get('ram_gb'))}",
                 f"Graphics: {gpu_family(pc.get('gpu'))}"
                 + (f", driver {str(pc.get('driver')).split('.')[0]}" if pc.get("driver") not in (None, "", "unknown")
                    else ""), ""]
    log = str(info.get("log") or "")
    if on("errors"):
        errs = errors_in(log)
        rows.append(f"== The last errors of the app ({len(errs)})")
        if not errs:
            rows.append("(none in the log)")
        for when, tb in errs:
            rows += [f"-- at {when}", strip_trace(tb, secrets)]
        rows.append("")
    if on("crash"):
        crash = info.get("crash") or {}
        rows.append("== The last crash")
        if crash.get("text"):
            rows += [f"Blender's crash file from {crash.get('when', '?')}:", strip_crash(crash["text"], secrets)]
        else:
            rows.append("(no crash since the app last started)")
        rows.append("")
    if on("log"):
        lines = [scrub(ln, secrets) for ln in tail(log)]
        rows += [f"== The end of the app's log ({len(lines)} lines)"] + (lines or ["(empty)"]) + [""]
    if on("backups") and info.get("backups"):
        rows += ["== Backups", scrub(info["backups"], secrets), ""]
    if on("pccheck"):
        rows += ["== The last PC check",
                 "\n".join(scrub(ln, secrets) for ln in str(info.get("pccheck") or "(never run)").splitlines()
                           if not ln.startswith("PC: ")), ""]
    if on("hub") and info.get("hub"):
        rows += ["== The Learning hub (your marks)",
                 "\n".join(scrub(ln, secrets, quotes=False) for ln in str(info["hub"]).splitlines()
                           if not ln.startswith("PC: ")), ""]
    extras = [f"{w}: {info[k]}" for k, w in (("screenshot", "Picture of the window"), ("project", "The project"))
              if on(k) and info.get(k)]
    if extras:
        rows += ["== Also in the zip"] + extras + [""]
    rows += ["== Never in this report", NEVER]
    return "\n".join(rows)


def zip_name(made: datetime.datetime | None = None) -> str:
    made = made or datetime.datetime.now()
    return f"Fresing-report-{made.strftime('%Y-%m-%d-%H%M')}.zip"


def bundle(path: str, text: str, files: dict | None = None) -> int:
    """Write the zip the tester attaches: ``report.txt`` + the ticked extras ({name in zip: file on disk}). Returns
    its size in bytes. A temporary name first, so a stopped write never leaves half a zip."""
    tmp = path + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("report.txt", text.replace("\n", "\r\n"))
        for arc, src in (files or {}).items():
            z.write(src, arc)
    os.replace(tmp, path)
    return os.path.getsize(path)


def _quote(s: str) -> str:
    """Percent-encoding for a mailto: link (RFC 6068: spaces as %20, never '+')."""
    safe = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._~")
    out = []
    for b in str(s).encode("utf-8"):
        c = chr(b)
        out.append(c if c in safe else f"%{b:02X}")
    return "".join(out)


def mail_body(version: str, zip_file: str, note: str, secrets=()) -> str:
    """The SHORT e-mail text: a mailto: link cannot carry an attachment, and long links break in some mail
    programs, so the report travels as the zip the tester drags in."""
    first = scrub(" ".join(str(note or "").split()), secrets, quotes=False)[:300]
    body = (f"Fresing Render {version} – report\n\n"
            f"What happened: {first or '(see the report)'}\n\n"
            f"Please attach the file {zip_file} – Explorer has just shown it (drag it into this e-mail).\n")
    return body[:MAIL_BODY_MAX]


def mailto(address: str, subject: str, body: str) -> str:
    return f"mailto:{address}?subject={_quote(subject)}&body={_quote(body)}"


def to_json(info: dict, ticks: dict) -> str:
    """What the window was opened with (for tests and the page)."""
    return json.dumps({"ticks": ticks, "keys": sorted(info)}, sort_keys=True)
