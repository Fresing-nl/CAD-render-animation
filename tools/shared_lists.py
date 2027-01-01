"""Task 0792: the lists every task writes again – the ONE place that says which files they are and who settles them.

Most tasks add a tour stop, a PC-check line, a function, a guide question, a recorded time. Each of those stands in a
data file as well, so two finished tasks conflict there although their code does not. ``LISTS`` names these files:

  * **written** – a command writes the file from the code (``command``). In a merge both sides' versions are out of
    date; the merge train and ``stamps.py --land`` run the command on the merged code.
  * **rows** – every task adds rows of its own (``merge``): both sides' rows are kept, a row only one side changed or
    took out follows that side, a row both sides changed differently stays a real conflict.

**Nothing may get lost.** A file written from merged code always agrees with that code – also when the merge dropped a
tour stop. So ``records`` reads what a file lists (stops, lines, functions, questions …); ``Expected`` works out from
both sides and their common base what the merged file has to hold, and ``Expected.problems`` compares. A difference stops
the merge: the train sends the task back, ``--land`` refuses, the precheck makes the run a full one. Values the code
works out from many places (a tour set's fingerprint: its model's hash, a shared helper) are not compared: the merged
code rightly gives a value neither side had. A merge a **person** made is judged the same way (``--settle``, ``--land``,
``--queue``: ``lost_by_hand``); where both sides changed one row, the person's choice stands, whatever it is.

To add a file: one ``Shared`` entry here (and, for ``rows``, its name in ``.gitattributes`` with ``merge=frcounts``, so
a plain ``git merge`` settles it as well). ``tests`` = the test files that judge the file.
"""
from __future__ import annotations

import collections
import contextlib
import functools
import gzip
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
import zlib
from dataclasses import dataclass, field

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY = 3                      # = ci_status.HISTORY (tests/test_shared_lists.py compares)
STAMPS = ("since", "changed", "added")          # written at merge time (tools/stamps.py), no part of a list's content


class TooLong(Exception):
    """A merge ran into its ``time_limit`` (task 0902)."""


FILE_S = float(os.environ.get("FR_MERGE_FILE_S") or 120)         # one file of one merge may take so long
_ends: list = []                                                 # the limits that run now, the outermost first


def _ring(*_):
    now = time.monotonic()
    raise TooLong(next((what for end, what in _ends if end <= now + 0.01), _ends[-1][1] if _ends else ""))


@contextlib.contextmanager
def time_limit(seconds: float, what: str):
    """``TooLong(what)`` when the block takes longer. Limits may stand in one another. By the clock's signal, so only in
    a program's main thread and not on Windows (there: no limit, as before) – the train's machine has both."""
    if not hasattr(signal, "setitimer") or threading.current_thread() is not threading.main_thread():
        yield
        return
    before = signal.signal(signal.SIGALRM, _ring)
    _ends.append((time.monotonic() + seconds, what))
    signal.setitimer(signal.ITIMER_REAL, max(0.001, min(end for end, _ in _ends) - time.monotonic()))
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        _ends.pop()
        signal.signal(signal.SIGALRM, before)
        if _ends:                                                # the outer one goes on (it rings at once when it is over)
            signal.setitimer(signal.ITIMER_REAL, max(0.001, min(end for end, _ in _ends) - time.monotonic()))


class Conflict(ValueError):
    """Both sides changed the same row in different ways: a person decides."""


@dataclass(frozen=True)
class Shared:
    path: str
    kind: str                    # "written" / "rows"
    records: object              # text -> {name: {field: value}}: what the file lists
    tests: tuple                 # the tests that judge it
    command: tuple = ()          # written: python + this, run in the merged tree
    blender: bool = False        # the command needs Blender as a Python module (the venv's bpy)
    merge: object = None         # rows: (base, ours, theirs) texts -> text; raises Conflict
    ordered: str = ""            # records whose order counts (order= in the code): the start of their names
    open: object = None          # rows: (base, ours, theirs) texts -> the records of a real conflict ``records`` do not show
    same: object = None          # (field, one value, another; ``_GONE`` / ``NEW`` = none) -> alike? (None = exactly equal)
    part: object = None          # written, slow: (problem lines, a file) -> (command that writes only what they are about
                                 # into the file, record name -> is it about that?), None = the whole list (task 0912)


# -------------------------------------------------------------------------------- what each file lists

def _load(text: str):
    """JSON; a name that stands twice in one object is an error (json.loads takes the last one without a word)."""
    def pairs(items):
        out = dict(items)
        if len(out) != len(items):
            raise ValueError("a name is listed twice: " + next(k for i, (k, _) in enumerate(items)
                                                                 if k in dict(items[:i])))
        return out
    return json.loads(text, object_pairs_hook=pairs)


def _plain(d: dict, *drop) -> dict:
    return {k: v for k, v in d.items() if k not in STAMPS and k not in drop}


def _put(out: dict, name: str, row: dict) -> None:
    if name in out:
        raise ValueError(f"{name} is listed twice")
    out[name] = row


def tour_records(text: str) -> dict:
    d, out = _load(text), {}
    for s in d["sets"]:
        _put(out, f"tour set {s['id']}", _plain(s))
    for s in d["stops"]:
        _put(out, f"tour stop {s['id']}", _plain(s, "number"))        # its number is its place in the list
    for sid in d["fingerprints"]:                    # their values depend on models and helpers of several sets
        _put(out, f"code of tour set {sid}", {})
    return out


def pccheck_records(text: str) -> dict:
    d, out = _load(text), {}
    for x in d["lines"]:
        _put(out, f"PC-check line {x['id']}", _plain(x))
    for n in d["names"]:
        _put(out, f"name {n} in pccheck/checks.py", {})
    return out


def function_records(text: str) -> dict:
    d, out = _load(text), {}
    for f in d["functions"]:
        _put(out, f"function {f['id']}", _plain(f))
    for table, v in d.items():
        if table == "task_workspaces":              # worked out: a new workspace also lists the other side's functions
            for ws, ids in v.items():
                _put(out, f"task workspace {ws}", {"functions+": ids})
        elif table != "functions":
            _put(out, f"table {table} of the function list", v if isinstance(v, dict) else {"value": v})
    return out


def step_records(text: str) -> dict:
    """tests/data/steps_0585g/dump.json.gz (task 0853): every step and every Build of every animation, a field each –
    the setting, the row of the drawn box, the keyed curve that differs is named."""
    d, out = _load(text), {}
    _put(out, "the step dump", {"kinds_seen": d["kinds_seen"], "errors": d["errors"]})
    drawn = lambda log: [json.dumps([re.sub(r"\d+(?=/|$)", "", x[0]), *x[1:]], ensure_ascii=False, sort_keys=True)
                         for x in log]                       # a path counts the calls before it: no part of the row
    for sid, anims in d["sets"].items():
        _put(out, f"steps of set {sid}", {})
        for name, a in anims.items():
            for i, st in enumerate(a["steps"]):
                row = {k: v for k, v in st.items() if k not in ("settings", "box", "row")}
                row.update({f"setting {k}": v for k, v in st["settings"].items()})
                row.update({"list row~": drawn(st["row"]), "step box~": drawn(st["box"])})
                _put(out, f"{sid} / {name} / step {i + 1} ({st['kind']})", row)
            b = a["build"]
            row = {k: v for k, v in b.items() if k not in ("keys", "warnings")}
            row.update({f"curve {k}": v for k, v in b.get("keys", {}).items()})
            _put(out, f"{sid} / {name} / Build", {**row, "warnings~": b.get("warnings", [])})
    return out


def _same_step(k: str, a, b) -> bool:
    if a is NEW:                                           # a setting the app has since got: neither dump had it
        return k.startswith("setting ")
    if k.startswith("curve ") and _GONE not in (a, b):
        from steps_dump_0585g import same_key
        return same_key(a, b)
    return _eq(a, b)


def step_part(lines: list[str], out: str) -> tuple | None:
    """Only the sets of the test tour the lines name (task 0912: ~7 s for one set, ~60 s for all of them)."""
    sets = {(m.group(1) or m.group(2)) if m else "" for m in (re.match(r"(\w+) / |steps of set (\w+) is ", ln) for ln in lines)}
    if not sets or "" in sets:
        return None
    return (("tools/steps_dump_0585g.py", out, "--sets", ",".join(sorted(sets))),
            lambda name: name.startswith(tuple(f"{s} / " for s in sets)) or name in {f"steps of set {s}" for s in sets})


def field_records(text: str) -> dict:
    d, out = _load(text), {}
    for part in ("fields", "keys"):
        for name, row in d[part].items():
            _put(out, f"saved {part[:-1]} {name}", row)
    return out


def question_rows(text: str) -> list[tuple[str, list, str]]:
    """tests/data/guide_questions.json, one question a line: [(question, anchors, the line as written)]."""
    lines = text.splitlines()
    if [x.strip() for x in (lines[:1] + lines[-1:])] != ["[", "]"]:
        raise ValueError("not one question a line")
    out = []
    for ln in lines[1:-1]:
        q, anchors = _load(ln.strip().removesuffix(","))
        out.append((q, anchors, ln.rstrip().removesuffix(",")))
    if [[q, a] for q, a, _ in out] != _load(text):
        raise ValueError("not one question a line")
    return out


def question_records(text: str) -> dict:
    out = {}
    for q, anchors in _load(text):                   # as one text: two answers to one question are never joined
        _put(out, f"guide question '{q}'", {"anchors": json.dumps(anchors, ensure_ascii=False)})
    return out


def time_records(text: str) -> dict:
    """The recorded seconds by test: a name is what may not get lost, its number is the planner's estimate."""
    return {f"recorded time {part}: {k}": {} for part, d in _load(text).items()
            if isinstance(d, dict) and not part.endswith("history") for k in d}


def second_records(text: str) -> dict:
    return {f"recorded seconds of tour set {k}": {} for k in _load(text)}


def word_rows(text: str) -> tuple[str, list, str]:
    """docs/SEARCH-WORDS.md: (the text before the rows, [(what it means, [words])], the text after)."""
    head, sep, rest = text.partition("| --- | --- |\n")
    lines = rest.splitlines(keepends=True)
    n = next((i for i, ln in enumerate(lines) if not ln.startswith("|")), len(lines))
    if not sep or not n:
        raise ValueError("no table of words")
    rows = []
    for ln in lines[:n]:
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) != 2:
            raise ValueError(f"not two columns: {ln.strip()[:60]}")
        rows.append((cells[1], [w.strip() for w in cells[0].split(",") if w.strip()]))
    return head + sep, rows, "".join(lines[n:])


def word_records(text: str) -> dict:
    return {f"search word '{w}' for {means}": {} for means, words in word_rows(text)[1] for w in words}


def _word_keys(rows: list, base: dict) -> dict:
    """{(meaning, n): words}. Some meanings have two rows: a row is the base's row it shares the most words with (never
    just "the second one" – the first may have been taken out), else a new one, counted on."""
    out, free = {}, dict(base)
    pairs = sorted(((len(set(words) & set(bw)), -i, k) for i, (means, words) in enumerate(rows)
                    for k, bw in base.items() if k[0] == means and set(words) & set(bw)),
                   key=lambda x: (-x[0], -x[1], x[2]))
    key = {}
    for _, i, k in pairs:
        if -i not in key and k in free:
            key[-i] = k
            del free[k]
    for i, (means, words) in enumerate(rows):
        k = key.get(i)
        n = 1 + max((m for w, m in base if w == means), default=0)
        while k is None:
            k = (means, n) if (means, n) not in out else None
            n += 1
        out[k] = words
    return out


def _word_tables(base: str, ours: str, theirs: str) -> tuple:
    b, o, t = (word_rows(x) for x in (base, ours, theirs))
    kb = _word_keys(b[1], {})
    return (b, o, t), (kb, _word_keys(o[1], kb), _word_keys(t[1], kb))


def words_open(base: str, ours: str, theirs: str) -> set:
    """The words of the rows one side took out and the other changed: a person says what becomes of them."""
    tables = _word_tables(base, ours, theirs)[1]
    b, o, t = tables
    return {f"search word '{w}' for {k[0]}" for k in b if (k in o) != (k in t) and (o.get(k) or t.get(k)) != b[k]
            for d in tables for w in d.get(k, ())}


# -------------------------------------------------------------------------------- merging the rows

_GONE = object()
NEW = object()                   # ``Shared.same``'s first value: a field no side ever had


def merge3(base, ours, theirs, both, name: str = ""):
    """One value (or ``_GONE``) from three: the side that changed it wins; ``both(name, base, ours, theirs)`` decides
    when both did, differently."""
    if ours is not _GONE and theirs is not _GONE and _eq(ours, theirs) or (ours is _GONE and theirs is _GONE):
        return ours
    if _eq(base, ours):
        return theirs
    if _eq(base, theirs):
        return ours
    return both(name, base, ours, theirs)


def _eq(a, b) -> bool:
    if a is b or a is _GONE or b is _GONE:
        return a is b
    return a == b and json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)      # True is not 1 here


def _clash(name, *_):
    raise Conflict(f"both sides changed {name}")


def merge_dicts(base: dict, ours: dict, theirs: dict, both=_clash, name: str = "") -> dict:
    """Key by key, in our order; a key only theirs has goes in behind the key it stands behind there."""
    out = {}
    for k in _order(list(base), list(ours), list(theirs)):
        v = merge3(base.get(k, _GONE), ours.get(k, _GONE), theirs.get(k, _GONE), both, f"{name}{k}")
        if v is not _GONE:
            out[k] = v
    return out


def _order(base: list, ours: list, theirs: list) -> list:
    """Every name of the three once: ours in order, each other name behind the one before it in its own list."""
    out = list(ours)
    have = set(out)
    for side in (theirs, base):
        at, seen = None, {n: i for i, n in enumerate(out)}
        for k in side:
            if k not in have:
                i = 0 if at is None else out.index(at) + 1
                while i < len(out) and out[i] not in seen:          # behind what this side put here already
                    i += 1
                out.insert(i, k)
                have.add(k)
            at = k
    return out


def merge_questions(base: str, ours: str, theirs: str) -> str:
    rows = []
    for t in (base, ours, theirs):
        r = question_rows(t)
        if len({q for q, _, _ in r}) != len(r):
            raise Conflict("a question is listed twice on one side")
        rows.append({q: [a, ln] for q, a, ln in r})
    strip = [{q: v[0] for q, v in d.items()} for d in rows]
    got = merge_dicts(*strip, name="the question ")
    line = lambda q: next(d[q][1] for d in (rows[1], rows[2]) if q in d and _eq(d[q][0], got[q]))
    return "[\n" + ",\n".join(line(q) for q in got) + "\n]\n"


def merge_words(base: str, ours: str, theirs: str) -> str:
    """Row by row; the words both sides added to one row are all kept, a word one side took out goes."""
    def both(name, vb, vo, vt):
        if _GONE in (vo, vt):
            raise Conflict(f"one side took out {name}, the other changed it")
        vb = [] if vb is _GONE else vb
        return [w for w in vo if w in vt or w not in vb] + [w for w in vt if w not in vb and w not in vo]

    (b, o, t), tables = _word_tables(base, ours, theirs)
    head, tail = (merge3(b[i], o[i], t[i], _clash, "the text round the words") for i in (0, 2))
    rows = merge_dicts(*tables, both, "the words for ")
    return head + "".join(f"| {', '.join(words)} | {means} |\n" for (means, _), words in rows.items() if words) + tail


def _field_row(name, vb, vo, vt):
    """A row both sides changed: only the files that use the key (written from the code by ``compat_fields --record``)
    – both sides' files; anything else in it is a choice someone made: a real conflict."""
    rows = (vb, vo, vt)
    if not all(isinstance(r, dict) and isinstance(r.get("files"), list) for r in rows) \
            or not all(_eq({**r, "files": 0}, {**vb, "files": 0}) for r in rows):
        _clash(name)
    fb, fo, ft = (r["files"] for r in rows)
    return {**vb, "files": sorted({f for f in fo + ft if (f in fo and f in ft) or f not in fb})}


def merge_fields(base: str, ours: str, theirs: str) -> str:
    b, o, t = (_load(x) for x in (base, ours, theirs))
    got = {}
    for part in _order(list(b), list(o), list(t)):
        three = [d.get(part, _GONE) for d in (b, o, t)]
        got[part] = merge_dicts(*three, _field_row, part + " ") if all(isinstance(x, dict) for x in three) \
            else merge3(*three, _clash, part)
    # as core/compat_fields.dump writes it
    return json.dumps(got, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def merge_times(base: str, ours: str, theirs: str) -> str:
    """The recorded times (tools/ci_times.json, tools/ci_layout_times.json): by test; one both sides recorded keeps the
    last ``HISTORY`` values of both and the slowest of them; the note says both runs."""
    def both(name, b, o, t):
        if isinstance(o, dict) and isinstance(t, dict):
            return merge_dicts(b if isinstance(b, dict) else {}, o, t, both, name + " ")
        num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
        if num(o) and num(t):
            return max(o, t)
        if isinstance(o, list) and isinstance(t, list):
            old = b if isinstance(b, list) else []
            new = t
            for n in range(min(len(old), len(t)), 0, -1):            # their new values: what follows the end of the base
                if t[:n] == old[-n:]:
                    new = t[n:]
                    break
            return (o + new)[-HISTORY:]
        if isinstance(o, str) and isinstance(t, str):
            return o if t in o else t if o in t else f"{o}; {t}"
        if o is _GONE or t is _GONE:              # taken out on one side (a test renamed or made shorter): gone
            return _GONE
        raise Conflict(f"both sides changed {name}")

    b, o, t = (_load(x) for x in (base, ours, theirs))
    got = merge_dicts(b, o, t, both)
    histories = lambda d: {**{k.removesuffix("_history"): h for k, h in d.items() if k.endswith("_history") and k[0] != "_"},
                           **(d.get("_history") or {})}
    sides = [histories(d) for d in (o, t)]
    for kind, h in histories(got).items():                # the recorder's rule: the slowest of the values kept
        have = next((got[p] for p in (kind, kind + "_files") if isinstance(got.get(p), dict)), {})
        for k, values in h.items():
            if k in have and values and all(values != (d.get(kind) or {}).get(k) for d in sides):
                have[k] = round(max(values), 1)
    return json.dumps(got, indent=1, ensure_ascii=False) + "\n"


# -------------------------------------------------------------------------------- the list

LISTS = (
    Shared("tests/data/tour_dump_0585d3.json", "written", tour_records, ("tests/test_tour_split.py",),
           command=("tests/test_tour_split.py", "--write"), blender=True, ordered="tour stop "),
    Shared("tests/data/pccheck_dump_0585d1.json", "written", pccheck_records, ("tests/test_pccheck_split.py",),
           command=("tests/test_pccheck_split.py", "--write"), blender=True, ordered="PC-check line "),
    Shared("tests/data/functions_dump.json", "written", function_records, ("tests/test_functions_split.py",),
           command=("tests/test_functions_split.py", "--write"), ordered="function "),
    Shared("tests/data/steps_0585g/dump.json.gz", "written", step_records, ("tests/test_step_kinds_0585g.py",),
           command=("tools/steps_dump_0585g.py", "--write"), blender=True, same=_same_step, part=step_part),
    Shared("tests/data/guide_questions.json", "rows", question_records,
           ("tests/test_user_guide.py", "tests/test_guide_search.py", "tests/test_app_search.py"),
           merge=merge_questions),
    Shared("docs/SEARCH-WORDS.md", "rows", word_records,
           ("tests/test_user_guide.py", "tests/test_guide_search.py", "tests/test_app_search.py"), merge=merge_words,
           open=words_open),
    Shared("tests/data/tour_set_seconds.json", "rows", second_records, ("tests/test_tour.py",), merge=merge_times),
    Shared("tests/data/compat/fields.json", "rows", field_records, ("tests/test_compat_fields.py",),
           merge=merge_fields),
    Shared("tools/ci_times.json", "rows", time_records, ("tests/test_ci_tools.py",), merge=merge_times),
    Shared("tools/ci_layout_times.json", "rows", time_records, ("tests/test_ci_tools.py",), merge=merge_times),
)
BY_PATH = {x.path: x for x in LISTS}
WRITTEN = tuple(x for x in LISTS if x.kind == "written")
ROWS = tuple(x for x in LISTS if x.kind == "rows")


# -------------------------------------------------------------------------------- nothing lost

class _Virtual(str):
    """The common base of two commits that have several (a task built on another task that merged main): no text, the
    records alone."""
    records: dict


class _Either:
    """A field both sides changed: git settled the code it is read from (or stopped there), so any value may come out."""

    def __repr__(self):
        return "(either side's)"


EITHER = _Either()


def _merged_list(b, o, t):
    """A list of names both sides changed (a workspace's functions …): what must be in it, whatever the order."""
    if not all(isinstance(x, list) for x in (b, o, t)):
        return EITHER                                                # new on both sides, or no list on one
    keep = [x for x in b if x in o and x in t] + [x for x in o + t if x not in b]
    return ("names", sorted({json.dumps(x, sort_keys=True) for x in keep}))


def _drawn(b, o, t):
    """Rows of a drawn box (or warnings) both sides changed: how often each row may stand in the merged one, (least,
    most). A row neither side touched keeps its number; one both added may stand there once or twice."""
    count = lambda x: collections.Counter(x if isinstance(x, list) else ())
    b, t = count(b), count(t)
    o = dict(o[1]) if isinstance(o, tuple) else {k: (n, n) for k, n in count(o).items()}
    out = {}
    for k in {*b, *o, *t}:
        (lo, hi), nb, nt = o.get(k, (0, 0)), b[k], t[k]
        if lo == hi == nb:
            lo = hi = nt
        elif nt != nb:
            lo, hi = max(0, min(lo, nt, lo + nt - nb)), max(hi, nt, hi + nt - nb)
        out[k] = (lo, hi)
    return ("drawn", tuple(sorted(out.items())))


def expected_records(base: dict, ours: dict, theirs: dict, strict: bool = False, person: bool = False,
                     same=None) -> dict:
    """What the merge of three ``records`` has to list. ``ours`` may be an earlier answer of this function (a train's
    third task). A row one side took out and the other changed: Conflict. A field both sides changed: ``EITHER``
    (a written file: the merged code says), ``strict`` (a rows file: a person has to say) Conflict. ``person``: a
    person has said – only in place of such a conflict stands ``EITHER`` (the row may be there or not, the field may
    be anything); every other row is asked for as ever. ``same``: ``Shared.same``."""
    alike = same or (lambda k, a, b: _eq(a, b))
    out = {}
    for name in list(ours) + [n for n in theirs if n not in ours]:
        b, o, t = base.get(name), ours.get(name), theirs.get(name)
        if EITHER in (b, o, t):
            out[name] = EITHER
            continue
        if o is None or t is None:
            side = t if o is None else o
            if b is None:
                out[name] = side                                     # new on one side
            elif _rows_eq(b, side, alike):
                continue                                             # taken out on the other side
            elif person:
                out[name] = EITHER
            else:
                raise Conflict(f"one side took out {name}, the other changed it")
            continue
        row = {}
        for k in list(o) + [k for k in t if k not in o]:
            vb, vo, vt = (d.get(k, _GONE) if d is not None else _GONE for d in (b, o, t))
            if vo is EITHER:
                row[k] = EITHER
            elif isinstance(vo, tuple) and vo[0] == "drawn":
                row[k] = vo if alike(k, vb, vt) else _drawn(vb, vo, vt)
            elif isinstance(vo, tuple):                              # ("names", …): this side adds and takes out too
                vo_ = [json.loads(x) for x in vo[1]]
                row[k] = vo if _eq(vb, vt) else _merged_list(vb, vo_, vt)
            elif alike(k, vo, vt) or alike(k, vb, vt):
                row[k] = vo
            elif alike(k, vb, vo):
                row[k] = vt
            elif k.endswith("~"):
                row[k] = _drawn(vb, vo, vt)
            elif isinstance(vo, list) and isinstance(vt, list):
                row[k] = _merged_list(vb, vo, vt)
            elif strict and not person:
                raise Conflict(f"both sides changed {name}")
            else:
                row[k] = EITHER
        out[name] = row                                              # ``_GONE`` stays: a side took that field out
    return out


def _rows_eq(a: dict, b: dict, alike=lambda k, a, b: _eq(a, b)) -> bool:
    a, b = ({k: v for k, v in d.items() if v is not _GONE} for d in (a, b))
    return a.keys() == b.keys() and all(not isinstance(b[k], (tuple, _Either)) and alike(k, a[k], b[k]) for k in a)


ADDED = "there, but neither side has it"


def _short(v) -> str:
    text = "nothing" if v is _GONE else json.dumps(v, ensure_ascii=False)
    return text if len(text) <= 90 else text[:87] + "…"


def _drawn_problems(name: str, k: str, w, h) -> list[str]:
    """The rows of a drawn box that are gone or new against what it must have (a list, or ``_drawn``'s bounds)."""
    have = collections.Counter(h if isinstance(h, list) else ())
    exact = not isinstance(w, tuple)
    want = {r: (n, n) for r, n in collections.Counter(w if isinstance(w, list) else ()).items()} if exact else dict(w[1])
    out = [f"{name}: {k[:-1]} lost the row {_short(r)}" for r, (lo, _) in want.items() if have[r] < lo]
    out += [f"{name}: {k[:-1]} has a row nobody's change explains: {_short(r)}" for r, n in have.items()
            if n > want.get(r, (0, 0))[1]]
    if exact and not out and not _eq(w, h):
        out.append(f"{name}: the rows of {k[:-1]} stand in another order")
    return out


def compare(want: dict, have: dict, same=None) -> list[str]:
    """What the merged list lost, gained or changed against ``want`` (``expected_records``), in plain lines."""
    alike = same or (lambda k, a, b: _eq(a, b))
    out = [f"{n} is lost" for n, row in want.items() if n not in have and row is not EITHER]
    out += [f"{n} is {ADDED}" for n in have if n not in want]
    for n, row in want.items():
        if n not in have or row is EITHER:
            continue
        for k in sorted(set(row) | set(have[n])):
            w, h = row.get(k, _GONE), have[n].get(k, _GONE)
            if w is EITHER or w is _GONE and h is _GONE:
                continue
            if k.endswith("~"):                    # the rows of a drawn box
                out += _drawn_problems(n, k, w, h)
                continue
            if k.endswith("+"):                    # a list the code works out: more may stand in it, never less
                asked = set(w[1]) if isinstance(w, tuple) else {json.dumps(x, sort_keys=True) for x in w or ()}
                less = asked - {json.dumps(x, sort_keys=True) for x in (h if isinstance(h, list) else ())}
                if less:
                    out.append(f"{n}: {k[:-1]} lost {', '.join(sorted(less)[:5])}")
                continue
            if isinstance(w, tuple):
                got = {json.dumps(x, sort_keys=True) for x in h} if isinstance(h, list) else set()
                if got != set(w[1]):
                    out.append(f"{n}: {k} lost or gained {', '.join(sorted(got ^ set(w[1]))[:5])}")
            elif not alike(k, NEW if same and k not in row else w, h):
                out.append(f"{n}: {k} is not what the side that changed it has" if same is None else
                           f"{n}: {k} came out as {_short(h)}, not {_short(w)} as before the merge")
    return out


UNREADABLE = (ValueError, KeyError, TypeError, AttributeError, StopIteration)        # Conflict is a ValueError


def _records(x: Shared, text: str | None) -> dict:
    return text.records if isinstance(text, _Virtual) else x.records(text) if text else {}


def _other_order(x: Shared, *texts) -> bool:
    """One side put the ordered records (tour stops …) in another order, and the merged file does not have it."""
    if not x.ordered or isinstance(texts[0], _Virtual) or not texts[0]:
        return False
    lists = [[n for n in _records(x, t) if n.startswith(x.ordered)] for t in texts]
    common = set.intersection(*map(set, lists))
    b, o, t, m = ([n for n in names if n in common] for names in lists)
    return m != (o if t in (b, o) else t) and (o in (b, t) or t == b)


def check_merge(path: str, base: str, ours: str, theirs: str, merged: str) -> list[str]:
    """[] when ``merged`` holds what both sides' versions of the listed file ``path`` ask for, else plain lines. Reads
    text only (no Blender): the precheck runs it on GitHub."""
    x = BY_PATH[path]
    try:
        want = expected_records(*(_records(x, t) for t in (base, ours, theirs)), strict=x.kind == "rows",
                                same=x.same)
        out = [f"{path}: {p}" for p in compare(want, x.records(merged), x.same)]
        if not out and _other_order(x, base, ours, theirs, merged):
            out.append(f"{path}: the order one side gave them (order=) is lost")
        return out
    except Conflict as exc:
        return [f"{path}: {exc}"]
    except UNREADABLE as exc:
        return [f"{path} cannot be read: {exc}"]


def check_commits(cwd: str, base: str, ours: str, theirs: str, merged: str) -> dict[str, list[str]]:
    """Every listed file of the commit ``merged`` against the two commits it merges: {path: what is wrong}; [] = holds
    all, a path both sides left alone and the merge too is not named. ``base``: ``bases()``."""
    out = {}
    for x in LISTS:
        o, t, m = (blob(cwd, r, x.path) for r in (ours, theirs, merged))
        try:
            b = base_for(cwd, base, x, o, t)
        except UNREADABLE as exc:
            out[x.path] = [f"{x.path}: {exc}"]
            continue
        if b == o == t == m:
            continue
        if None in (o, t, m):
            side = o if t in (b, o) else t if o == b else _GONE            # deleted, or new on one side
            out[x.path] = [] if m == side else [f"{x.path}: deleted or new on one side, and not as that side has it"]
            continue
        out[x.path] = check_merge(x.path, b, o, t, m)
    return out


def merges_of(cwd: str, head: str, main: str) -> list[tuple[str, str, str]]:
    """The merges of ``main`` on the branch ``head``, newest first: [(merge, the branch before it, main then)]."""
    out = []
    for m in _git(cwd, "rev-list", "--merges", "--first-parent", "--max-count=30", head, f"^{main}").stdout.split():
        ours, theirs = _git(cwd, "rev-parse", f"{m}^1", f"{m}^2").stdout.split()[:2]
        if _git(cwd, "merge-base", "--is-ancestor", theirs, main).returncode == 0:        # else: another branch
            out.append((m, ours, theirs))
    return out


def lost_by_hand(cwd: str, head: str, main: str) -> list[str]:
    """The merges of ``main`` on the branch ``head`` (made by a person, or by ``--land``): what a listed file lost in one
    of them and still lacks in ``head``. A row taken out in a later commit is no loss: that was on purpose."""
    out = []
    for m, ours, theirs in merges_of(cwd, head, main):
        base = bases(cwd, ours, theirs)
        for x in LISTS:
            try:
                o, t = blob(cwd, ours, x.path), blob(cwd, theirs, x.path)
                want = _by_hand(x, base_for(cwd, base, x, o, t), o, t)
                now, then = (_losses(want, x, blob(cwd, c, x.path)) for c in (head, m))
            except UNREADABLE:
                continue                                                 # its own tests say so
            out += [f"{x.path}: {line}" for line in now if line in then and f"{x.path}: {line}" not in out]
        out += [x for x in _tasks_by_hand(cwd, m, ours, theirs, head) if x not in out]
    return out


def _tasks_by_hand(cwd: str, merge: str, ours: str, theirs: str, head: str) -> list[str]:
    """The same for TASKS.md (task 0853): the task numbers the merge dropped that stand nowhere in ``head`` either."""
    import merge_train
    import task_list
    texts = [blob(cwd, c, task_list.PATH) for c in (ours, theirs, merge, head)]
    if None in texts:
        return []
    try:
        base = merge_train.tasks_base(cwd, ours, theirs)
        then, now = (task_list.lost(base, *texts[:2], x, by_hand=True) for x in texts[2:])
    except UNREADABLE:
        return []
    return [f"{task_list.PATH}: {line}" for line in now if line in then]


def _by_hand(x: Shared, b, o, t) -> dict:
    """What a merge a person settled has to list (nothing when a side has no such file)."""
    if o is None or t is None:
        return {}
    want = expected_records(*(_records(x, v) for v in (b, o, t)), person=True, same=x.same)
    if x.open and b:
        want.update({n: EITHER for n in x.open(b, o, t)})
    return want


def _losses(want: dict, x: Shared, text: str | None) -> list[str]:
    """``compare`` without the rows a person added in the merge."""
    return [ln for ln in compare(want, _records(x, text), x.same) if not ln.endswith(ADDED)] if want else []


# -------------------------------------------------------------------------------- a merge in a work tree

def _git(cwd, *args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, encoding="utf-8")


def settle_rows(path: str, base: str, ours: str, theirs: str) -> str | None:
    """git's merge driver (``merge_train.merge_driver``): the merged text of a ``rows`` file; None = a real conflict."""
    x = BY_PATH[path]
    try:
        text = x.merge(base or _empty(x), ours, theirs)
        return None if check_merge(path, base, ours, theirs, text) else text
    except UNREADABLE:
        return None


def no_base(path: str, base: str) -> str:
    """Why a rows file has no base git's merge driver can go by ('' = it has one), in words."""
    try:
        BY_PATH[path].records(base or _empty(BY_PATH[path]))
        why = "" if base.strip() else "new on both sides, or no common ancestor in this clone"
    except UNREADABLE:
        why = "several common ancestors, and git could not make one text of them"
    return why and (why + " – git's conflict stands. After a shallow clone: git merge --abort, git fetch --unshallow origin, "
                    "merge again; else python3 tools/merge_train.py --settle takes the real ancestors.")


def _text(path: str, raw: bytes) -> str:
    return (gzip.decompress(raw) if path.endswith(".gz") else raw).decode("utf-8")


def blob(cwd: str, ref: str, path: str) -> str | None:
    r = subprocess.run(["git", "-C", cwd, "show", f"{ref}:{path}"], capture_output=True)
    try:
        return None if r.returncode else _text(path, r.stdout)
    except (UnicodeDecodeError, OSError, EOFError, zlib.error):
        return "\0 not UTF-8"                       # no reader takes it: a real conflict, never a traceback


def bases(cwd: str, a: str, b: str) -> str:
    """The common bases of two commits, best first, with a space between (mostly one). git's own merge takes all."""
    return " ".join(_git(cwd, "merge-base", "--all", a, b).stdout.split())


def base_text(cwd: str, base: str, x: Shared) -> str | None:
    """The listed file at the merge base (``bases()``). Several bases: their own merge, as git makes one – with one of
    them alone, a row the other had already lost or gained would come back or go."""
    commits = base.split()
    if not commits:
        return None
    text, ref = blob(cwd, commits[0], x.path), commits[0]
    for c in commits[1:]:
        t = blob(cwd, c, x.path)
        if t == text:
            continue
        if t is None or text is None:
            raise Conflict("two merge bases, one without this file")
        b = base_text(cwd, bases(cwd, ref, c), x)
        if x.merge:
            text = x.merge(b if b else _empty(x), text, t)
        else:
            rows = expected_records(*(_records(x, v) for v in (b, text, t)), person=True, same=x.same)
            text = _Virtual("\0 several bases")
            text.records = rows
    return text


def base_for(cwd: str, base: str, x: Shared, ours: str | None, theirs: str | None) -> str | None:
    """``base_text`` for the merge of these two. Several ancestors that changed one row differently have no common text
    (task 0902): then each is tried by itself, and when all give the SAME merge any one of them is the base; else a row
    could come back or go unseen, so the conflict stands."""
    try:
        return base_text(cwd, base, x)
    except Conflict:
        if not x.merge or ours is None or theirs is None:
            raise
        each = [blob(cwd, c, x.path) for c in base.split()]
        try:
            if None in each or len({x.merge(b, ours, theirs) for b in each}) != 1:
                raise Conflict
        except Conflict:
            raise Conflict("the common ancestors differ in a row that matters here") from None
        return each[0]


def _write(cwd: str, path: str, text: str) -> None:
    raw = text.encode("utf-8")
    with open(os.path.join(cwd, path), "wb") as fh:
        fh.write(gzip.compress(raw, mtime=0) if path.endswith(".gz") else raw)


@functools.lru_cache(maxsize=None)
def python_for(blender: bool) -> str:
    """A Python that can run a command of the list ('' = none here): this one, else the venv's (CLAUDE.md section 4).
    Blender is really loaded once (~2 s): a venv that is there but does not load must not send a task back."""
    if not blender:
        return sys.executable
    for exe in (sys.executable, os.path.expanduser("~/venv/bin/python")):
        try:
            if subprocess.run([exe, "-c", "import bpy, numpy"], capture_output=True, timeout=120).returncode == 0:
                return exe
        except (OSError, subprocess.TimeoutExpired):
            pass
    return ""


NO_BLENDER = ("its command needs Blender as a Python module (~/venv, CLAUDE.md section 4), which is not here – git's "
              "conflict stands")


def can_settle(cwd: str, base: str, ours: str, theirs: str, path: str) -> bool:
    """Would a merge of the two commits settle the listed file ``path``? (the train: is a conflict one with main?)"""
    x = BY_PATH.get(path)
    if x is None or (x.blender and not python_for(True)):
        return False
    o, t = (blob(cwd, r, path) for r in (ours, theirs))
    if o is None or t is None:
        return False
    try:
        b = base_for(cwd, base, x, o, t)
        expected_records(*(_records(x, v) for v in (b, o, t)), strict=x.kind == "rows", same=x.same)
        if x.merge:
            x.merge(b or _empty(x), o, t)
    except UNREADABLE:
        return False
    return True


def _side_by_side(cwd: str, asks: list, seconds: float = 300) -> list[tuple]:
    """Run the commands [(Shared, its command)] at the same time in ``cwd`` -> [(Shared, exit code, what it said)]. Each in a
    group of its own: over the time – or when a ``time_limit`` round this rings – it ends with everything it started."""
    env = {k: v for k, v in os.environ.items() if k not in ("GH_TOKEN", "GITHUB_TOKEN")}         # no keys for them
    env["PYTHONIOENCODING"] = "utf-8"

    def end(p):
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except (OSError, AttributeError):
            p.kill()
        return p.communicate()[0] or ""
    jobs, out = [], []
    try:
        for x, command in asks:
            jobs.append((x, subprocess.Popen([python_for(x.blender), *command], cwd=cwd, env=env, stdout=subprocess.PIPE,
                                             stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                                             start_new_session=True)))
        for x, p in jobs:
            try:
                said = p.communicate(timeout=seconds)[0] or ""
            except subprocess.TimeoutExpired:
                said = end(p) + f"\n(stopped after {seconds / 60:.0f} min)"
            out.append((x, p.returncode, said))
    except BaseException:
        for _, p in jobs:
            if p.poll() is None:
                end(p)
        raise
    return out


def _not_written(x: Shared, said: str) -> str:
    return f"{x.path} could not be written again ({' '.join(x.command)}): " + " | ".join(said.strip().splitlines()[-3:])


@dataclass
class Expected:
    """The listed files of one merge, or of a train's merges one after another, in the work tree ``cwd``."""
    cwd: str
    want: dict = field(default_factory=dict)        # path -> expected records, for the files both sides changed
    owner: dict = field(default_factory=dict)       # (path, record) -> the task that brought it
    settled: list = field(default_factory=list)     # plain lines for the report
    can_write: bool = True                          # False: no Blender here – those files conflict as git says
    slow: set = field(default_factory=set)          # files whose merge ran into its time limit (task 0902)
    made: str = ""                                  # a merge commit a person made (``add(person=True)`` after it)

    def __post_init__(self):
        self.can_write = bool(python_for(True))

    def copy(self) -> tuple:
        return dict(self.want), dict(self.owner), list(self.settled)

    def back_to(self, saved: tuple) -> None:
        self.want, self.owner, self.settled = saved

    def add(self, base: str, ours: str, theirs: str, task: str = "", ours_task: str = "", person: bool = False) -> list[str]:
        """After (or during, stopped on conflicts) the merge of ``theirs`` into ``ours``: a rows file both sides changed
        is merged and staged, a written file either side changed waits for ``write_again`` (a shared helper changes what
        the other side's entry says). Returns the listed files that stay a real conflict (left as git left them).
        ``base``: ``bases()``. ``task`` / ``ours_task``: whose rows theirs / ours are. ``person``: a person settles or
        settled this merge – a file git has no conflict in (any more) is left as it is, only compared."""
        left, self.slow = [], set()
        stopped = set(_git(self.cwd, "diff", "--name-only", "--diff-filter=U").stdout.split())
        for x in LISTS:
            try:
                with time_limit(FILE_S, x.path):
                    stays = self._add(x, base, ours, theirs, task, ours_task, person, stopped)
            except TooLong as exc:                      # task 0902: named, never waited for
                if str(exc) != x.path:
                    raise                               # the whole merge's limit
                self.settled.append(f"{x.path}: a conflict – not merged within {FILE_S:.0f} s, stopped")
                self.slow.add(x.path)
                stays = True
            if stays:
                left.append(x.path)
        return left

    def _add(self, x: Shared, base: str, ours: str, theirs: str, task: str, ours_task: str, person: bool, stopped: set) -> bool:
        """``add`` for one listed file; True = it stays a conflict."""
        o, t = (blob(self.cwd, r, x.path) for r in (ours, theirs))
        if o is None and t is None:
            self.want.pop(x.path, None)
            return False
        try:
            b = base_for(self.cwd, base, x, o, t)
            if o is None or t is None:
                if b is not None and (o if t is None else t) != b:
                    raise Conflict("deleted on one side, changed on the other")
                if t is None:
                    self.want.pop(x.path, None)
                return False
            self._own(x, b, ((o, ours_task), (t, task)))
            known = x.path in self.want
            if o == t == b and not known or x.kind == "rows" and (o == t or t == b or o == b and not known):
                return False                            # git took the one side that changed it
            text, clash = o, None
            if x.merge:
                try:
                    text = x.merge(b or _empty(x), o, t)
                except Conflict as exc:
                    clash = exc
            if person:
                want = _by_hand(x, b, o, t)
            else:
                want = expected_records(_records(x, b), self.want.get(x.path) or _records(x, o), _records(x, t),
                                        strict=x.kind == "rows", same=x.same)
            if clash and (not person or x.path in stopped):
                self.want[x.path] = want
                raise clash
        except UNREADABLE as exc:
            if not person or x.path in stopped:
                self.settled.append(f"{x.path}: a real conflict – {exc}")
                return True
            return False
        self.want[x.path] = want
        if x.path in stopped:
            if x.blender and not self.can_write:
                self.settled.append(f"{x.path}: {NO_BLENDER}")
                return True
        elif person or x.kind == "written" or not self._lost(x, want):
            return False                                # git's own clean merge holds everything, or a person has it
        _write(self.cwd, x.path, text)
        _git(self.cwd, "add", "--", x.path)
        return False

    def _own(self, x: Shared, base: str | None, sides: tuple) -> None:
        """Whose the new rows are – also of a file only one side changed: the next task may lose them."""
        for text, who in sides:
            if who and text != base:
                try:
                    old = _records(x, base)
                    for name in x.records(text):
                        if name not in old:
                            self.owner.setdefault((x.path, name), who)
                except UNREADABLE:
                    pass                                # a file that cannot be read is said where it is merged

    def own(self, base: str, head: str, task: str) -> None:
        """``head`` holds ``base`` already (no merge): the rows it adds are ``task``'s."""
        for x in LISTS:
            h = blob(self.cwd, head, x.path)
            if h is not None:
                self._own(x, blob(self.cwd, base, x.path), ((h, task),))

    def write_again(self) -> list[str]:
        """Run the commands of the written files a side changed (side by side: ~20 s each with Blender). [] or why
        one could not be written."""
        todo = [x for x in WRITTEN if x.path in self.want and (self.can_write or not x.blender)]
        bad = []
        for x, code, said in _side_by_side(self.cwd, [(x, x.command) for x in todo]):
            if code:
                bad.append(_not_written(x, said))
            else:
                last = (said.strip().splitlines() or [""])[-1] if x.same else ""      # the step dump: what it kept
                self.settled.append(f"{x.path}: written again ({' '.join(x.command)})" + (f" – {last}" if last else ""))
        return bad

    def alone(self, about: dict[str, list[str]]) -> dict[str, list[str]]:
        """Task 0912: does the fault of a train's lists show in this work tree too (main, or main + one task)?
        ``about`` = {listed file: the train's problem lines about it, without the path}. A written file is written again
        even when nobody changed it here – a task whose code draws another box than its own dump says is the cause also
        when only the others brought a new dump –, a slow one only for what the lines name (``part``).
        -> {the same files: what is wrong here, [] = nothing}."""
        out, asks, keep = {p: [] for p in about}, [], {}
        with tempfile.TemporaryDirectory(prefix="fr-alone-") as tmp:
            for path, lines in about.items():
                x = BY_PATH[path]
                if path not in self.want:
                    try:
                        with open(os.path.join(self.cwd, path), "rb") as fh:
                            self.want[path] = x.records(_text(path, fh.read()))
                    except FileNotFoundError:
                        continue                                    # neither main nor the task has it
                    except (OSError, EOFError, zlib.error, *UNREADABLE) as exc:
                        out[path] = [f"cannot be read: {exc}"]
                        continue
                if x.kind == "written" and (self.can_write or not x.blender):
                    file = os.path.join(tmp, f"{len(asks)}-{os.path.basename(path)}")
                    part = x.part(lines, file) if x.part else None
                    if part:
                        keep[path] = (file, part[1])
                    asks.append((x, part[0] if part else x.command))
            for x, code, said in _side_by_side(self.cwd, asks):
                if code:
                    out[x.path] = [_not_written(x, said)[len(x.path) + 1:]]
            for path in about:
                if out[path] or path not in self.want:
                    continue
                file, mine = keep.get(path, ("", lambda name: True))
                want = {n: row for n, row in self.want[path].items() if mine(n)}
                out[path] = self._lost(BY_PATH[path], want, file, mine)
        return out

    def _lost(self, x: Shared, want: dict, file: str = "", mine=lambda name: True) -> list[str]:
        """What the listed file in the work tree (or a part of it written to ``file``) lacks against ``want``."""
        try:
            with open(file or os.path.join(self.cwd, x.path), "rb") as fh:
                have = x.records(_text(x.path, fh.read()))
            return compare(want, {n: row for n, row in have.items() if mine(n)}, x.same)
        except (OSError, EOFError, zlib.error, *UNREADABLE) as exc:
            return [f"cannot be read: {exc}"]

    def _on_purpose(self, x: Shared, want: dict, line: str) -> bool:
        """After a merge a person made: is this no loss of the merge? What they added in it, or took out in a commit
        after it (the merge had it, the branch's last commit does not)."""
        if line.endswith(ADDED):
            return True
        try:
            then, now = (_losses(want, x, blob(self.cwd, c, x.path)) for c in (self.made, "HEAD"))
        except UNREADABLE:
            return False
        return line not in then and line in now

    def problems(self) -> list[tuple[str, str]]:
        """[(plain line, the task it is about or '')] – what the files in the work tree lost against both sides."""
        out = []
        for path, want in self.want.items():
            x = BY_PATH[path]
            for line in self._lost(x, want):
                if self.made and self._on_purpose(x, want, line):
                    continue
                who = next((t for (p, n), t in self.owner.items() if p == path and
                            (line.startswith(n + " ") or line.startswith(n + ":"))), "")
                out.append((f"{path}: {line}", who))
        return out


def _empty(x: Shared) -> str:
    return {merge_questions: "[\n]\n", merge_words: "| --- | --- |\n"}.get(x.merge, "{}")
