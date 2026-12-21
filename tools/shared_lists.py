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
the merge: the train sends the task back, ``--land`` refuses, the precheck makes the run a full one.

To add a file: one ``Shared`` entry here (and, for ``rows``, its name in ``.gitattributes`` with ``merge=frcounts``, so
a plain ``git merge`` settles it as well). ``tests`` = the test files that judge the file.
"""
from __future__ import annotations

import functools
import json
import os
import subprocess
import sys
from dataclasses import dataclass, field

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY = 3                      # = ci_status.HISTORY (tests/test_shared_lists.py compares)
STAMPS = ("since", "changed", "added")          # written at merge time (tools/stamps.py), no part of a list's content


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


# -------------------------------------------------------------------------------- what each file lists

def _plain(d: dict, *drop) -> dict:
    return {k: v for k, v in d.items() if k not in STAMPS and k not in drop}


def _put(out: dict, name: str, row: dict) -> None:
    if name in out:
        raise ValueError(f"{name} is listed twice")
    out[name] = row


def tour_records(text: str) -> dict:
    d, out = json.loads(text), {}
    for s in d["sets"]:
        _put(out, f"tour set {s['id']}", _plain(s))
    for s in d["stops"]:
        _put(out, f"tour stop {s['id']}", _plain(s, "number"))        # its number is its place in the list
    for sid, f in d["fingerprints"].items():
        _put(out, f"code of tour set {sid}", {"fp": f["fp"]})
        for stop, g in f["stops"].items():
            _put(out, f"code of tour stop {stop}", {"set": sid, "fp": g["fp"]})
    return out


def pccheck_records(text: str) -> dict:
    d, out = json.loads(text), {}
    for x in d["lines"]:
        _put(out, f"PC-check line {x['id']}", _plain(x))
    for n in d["names"]:
        _put(out, f"name {n} in pccheck/checks.py", {})
    return out


def function_records(text: str) -> dict:
    d, out = json.loads(text), {}
    for f in d["functions"]:
        _put(out, f"function {f['id']}", _plain(f))
    for table, v in d.items():
        if table != "functions":
            _put(out, f"table {table} of the function list", v if isinstance(v, dict) else {"value": v})
    return out


def field_records(text: str) -> dict:
    d, out = json.loads(text), {}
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
        q, anchors = json.loads(ln.strip().removesuffix(","))
        out.append((q, anchors, ln.rstrip().removesuffix(",")))
    if [[q, a] for q, a, _ in out] != json.loads(text):
        raise ValueError("not one question a line")
    return out


def question_records(text: str) -> dict:
    out = {}
    for q, anchors in json.loads(text):
        _put(out, f"guide question '{q}'", {"anchors": anchors})
    return out


def time_records(text: str) -> dict:
    """The recorded seconds by test: a name is what may not get lost, its number is the planner's estimate."""
    return {f"recorded time {part}: {k}": {} for part, d in json.loads(text).items()
            if isinstance(d, dict) and not part.endswith("history") for k in d}


def second_records(text: str) -> dict:
    return {f"recorded seconds of tour set {k}": {} for k in json.loads(text)}


def word_rows(text: str) -> tuple[str, dict, str]:
    """docs/SEARCH-WORDS.md: (the text before the rows, {(what it means, which row of that meaning): words}, after)."""
    head, sep, rest = text.partition("| --- | --- |\n")
    lines = rest.splitlines(keepends=True)
    n = next((i for i, ln in enumerate(lines) if not ln.startswith("|")), len(lines))
    if not sep or not n:
        raise ValueError("no table of words")
    rows: dict = {}
    for ln in lines[:n]:
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) != 2:
            raise ValueError(f"not two columns: {ln.strip()[:60]}")
        i = 1
        while (cells[1], i) in rows:
            i += 1
        rows[(cells[1], i)] = [w.strip() for w in cells[0].split(",") if w.strip()]
    return head + sep, rows, "".join(lines[n:])


def word_records(text: str) -> dict:
    return {f"search words for {means} (row {i})": {"words": words} for (means, i), words in word_rows(text)[1].items()}


# -------------------------------------------------------------------------------- merging the rows

_GONE = object()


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
    if a is _GONE or b is _GONE:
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
    b, o, t = (word_rows(x) for x in (base, ours, theirs))

    def both(name, vb, vo, vt):
        if _GONE in (vo, vt):
            raise Conflict(f"one side took out {name}, the other changed it")
        vb = [] if vb is _GONE else vb
        return [w for w in vo if w in vt or w not in vb] + [w for w in vt if w not in vb and w not in vo]

    head, tail = (merge3(b[i], o[i], t[i], _clash, "the text round the words") for i in (0, 2))
    rows = merge_dicts(b[1], o[1], t[1], both, "the words for ")
    return head + "".join(f"| {', '.join(words)} | {means} |\n" for (means, _), words in rows.items()) + tail


def merge_fields(base: str, ours: str, theirs: str) -> str:
    b, o, t = (json.loads(x) for x in (base, ours, theirs))
    got = {}
    for part in _order(list(b), list(o), list(t)):
        three = [d.get(part, _GONE) for d in (b, o, t)]
        got[part] = merge_dicts(*three, name=part + " ") if all(isinstance(x, dict) for x in three) \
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

    return json.dumps(merge_dicts(*(json.loads(x) for x in (base, ours, theirs)), both), indent=1,
                      ensure_ascii=False) + "\n"


# -------------------------------------------------------------------------------- the list

LISTS = (
    Shared("tests/data/tour_dump_0585d3.json", "written", tour_records, ("tests/test_tour_split.py",),
           command=("tests/test_tour_split.py", "--write"), blender=True),
    Shared("tests/data/pccheck_dump_0585d1.json", "written", pccheck_records, ("tests/test_pccheck_split.py",),
           command=("tests/test_pccheck_split.py", "--write"), blender=True),
    Shared("tests/data/functions_dump.json", "written", function_records, ("tests/test_functions_split.py",),
           command=("tests/test_functions_split.py", "--write")),
    Shared("tests/data/guide_questions.json", "rows", question_records,
           ("tests/test_user_guide.py", "tests/test_guide_search.py", "tests/test_app_search.py"),
           merge=merge_questions),
    Shared("docs/SEARCH-WORDS.md", "rows", word_records,
           ("tests/test_user_guide.py", "tests/test_guide_search.py", "tests/test_app_search.py"), merge=merge_words),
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

class _Either:
    """A field both sides changed: git settled the code it is read from (or stopped there), so any value may come out."""

    def __repr__(self):
        return "(either side's)"


EITHER = _Either()


def _merged_list(b, o, t):
    """A list of names both sides changed (a workspace's functions …): what must be in it, whatever the order."""
    keep = [x for x in b if x in o and x in t] + [x for x in o + t if x not in b]
    return ("names", sorted({json.dumps(x, sort_keys=True) for x in keep}))


def expected_records(base: dict, ours: dict, theirs: dict, strict: bool = False, person: bool = False) -> dict:
    """What the merge of three ``records`` has to list. ``ours`` may be an earlier answer of this function (a train's
    third task). A row one side took out and the other changed: Conflict. A field both sides changed: ``EITHER``
    (a written file: the merged code says), ``strict`` (a rows file: a person has to say) Conflict. ``person``: a
    person has said – what both sides changed may be anything, a row one side took out and the other changed may be
    there or not (``EITHER`` in place of the row)."""
    out = {}
    for name in list(ours) + [n for n in theirs if n not in ours]:
        b, o, t = base.get(name), ours.get(name), theirs.get(name)
        if o is None or t is None:
            side = t if o is None else o
            if b is None:
                out[name] = side                                     # new on one side
            elif _rows_eq(b, side):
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
            elif isinstance(vo, tuple):                              # ("names", …): this side adds and takes out too
                vo_ = [json.loads(x) for x in vo[1]]
                row[k] = vo if _eq(vb, vt) else _merged_list(vb, vo_, vt) if isinstance(vt, list) else EITHER
            elif _eq(vo, vt) or _eq(vb, vt):
                row[k] = vo
            elif _eq(vb, vo):
                row[k] = vt
            elif person:
                row[k] = EITHER
            elif all(isinstance(x, list) for x in (vb, vo, vt)):
                row[k] = _merged_list(vb, vo, vt)
            elif strict:
                raise Conflict(f"both sides changed {name}")
            else:
                row[k] = EITHER
        out[name] = {k: v for k, v in row.items() if v is not _GONE}
    return out


def _rows_eq(a: dict, b: dict) -> bool:
    return a.keys() == b.keys() and all(not isinstance(b[k], (tuple, _Either)) and _eq(a[k], b[k]) for k in a)


def compare(want: dict, have: dict) -> list[str]:
    """What the merged list lost, gained or changed against ``want`` (``expected_records``), in plain lines."""
    out = [f"{n} is lost" for n, row in want.items() if n not in have and row is not EITHER]
    out += [f"{n} is there, but neither side has it" for n in have if n not in want]
    for n, row in want.items():
        if n not in have or row is EITHER:
            continue
        for k in sorted(set(row) | set(have[n])):
            w, h = row.get(k, _GONE), have[n].get(k, _GONE)
            if w is EITHER:
                continue
            if isinstance(w, tuple):
                got = {json.dumps(x, sort_keys=True) for x in h} if isinstance(h, list) else set()
                if got != set(w[1]):
                    out.append(f"{n}: {k} lost or gained {', '.join(sorted(got ^ set(w[1]))[:5])}")
            elif not _eq(w, h):
                out.append(f"{n}: {k} is not what the side that changed it has")
    return out


def check_merge(path: str, base: str, ours: str, theirs: str, merged: str) -> list[str]:
    """[] when ``merged`` holds what both sides' versions of the listed file ``path`` ask for, else plain lines. Reads
    text only (no Blender): the precheck runs it on GitHub."""
    x = BY_PATH[path]
    try:
        want = expected_records(*(x.records(t) if t else {} for t in (base, ours, theirs)), strict=x.kind == "rows")
        have = x.records(merged)
    except Conflict as exc:
        return [f"{path}: {exc}"]
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        return [f"{path} cannot be read: {exc}"]
    return [f"{path}: {p}" for p in compare(want, have)]


def check_commits(cwd: str, base: str, ours: str, theirs: str, merged: str) -> dict[str, list[str]]:
    """Every listed file of the commit ``merged`` against the two commits it merges: {path: what is wrong}; [] = holds
    all, a path both sides left alone and the merge too is not named."""
    out = {}
    for x in LISTS:
        b, o, t, m = (blob(cwd, r, x.path) for r in (base, ours, theirs, merged))
        if b == o == t == m:
            continue
        if None in (o, t, m):
            side = o if t == b else t if o == b else _GONE            # deleted, or new on one side
            out[x.path] = [] if m == side else [f"{x.path}: deleted or new on one side, and not as that side has it"]
            continue
        out[x.path] = check_merge(x.path, b if b is not None else "", o, t, m)
    return out


# -------------------------------------------------------------------------------- a merge in a work tree

def _git(cwd, *args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, encoding="utf-8")


def settle_rows(path: str, base: str, ours: str, theirs: str) -> str | None:
    """git's merge driver (``merge_train.merge_driver``): the merged text of a ``rows`` file; None = a real conflict."""
    x = BY_PATH[path]
    try:
        text = x.merge(base or _empty(x), ours, theirs)
        return None if check_merge(path, base, ours, theirs, text) else text
    except (ValueError, KeyError, TypeError, AttributeError, StopIteration):
        return None


def blob(cwd: str, ref: str, path: str) -> str | None:
    r = _git(cwd, "show", f"{ref}:{path}")
    return None if r.returncode else r.stdout


def _write(cwd: str, path: str, text: str) -> None:
    with open(os.path.join(cwd, path), "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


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
    texts = [blob(cwd, r, path) for r in (base, ours, theirs)]
    if x is None or None in texts or (x.blender and not python_for(True)):
        return False
    try:
        expected_records(*(x.records(t) for t in texts), strict=x.kind == "rows")
        if x.merge:
            x.merge(*texts)
    except (ValueError, KeyError, TypeError, AttributeError, StopIteration):
        return False
    return True


@dataclass
class Expected:
    """The listed files of one merge, or of a train's merges one after another, in the work tree ``cwd``."""
    cwd: str
    want: dict = field(default_factory=dict)        # path -> expected records, for the files both sides changed
    owner: dict = field(default_factory=dict)       # (path, record) -> the task that brought it
    settled: list = field(default_factory=list)     # plain lines for the report
    can_write: bool = True                          # False: no Blender here – those files conflict as git says

    def __post_init__(self):
        self.can_write = bool(python_for(True))

    def copy(self) -> tuple:
        return dict(self.want), dict(self.owner), list(self.settled)

    def back_to(self, saved: tuple) -> None:
        self.want, self.owner, self.settled = saved

    def add(self, base: str, ours: str, theirs: str, task: str = "", ours_task: str = "", keep: bool = False) -> list[str]:
        """After (or during, stopped on conflicts) the merge of ``theirs`` into ``ours``: every listed file both sides
        changed is settled in the work tree and staged – rows merged, a written file kept as ours until
        ``write_again``. Returns the listed files that stay a real conflict (left as git left them). ``task`` /
        ``ours_task``: whose rows theirs / ours are. ``keep``: the merge was settled by a person – the rows are left
        as they are, only compared."""
        left = []
        stopped = set(_git(self.cwd, "diff", "--name-only", "--diff-filter=U").stdout.split())
        for x in LISTS:
            b, o, t = (blob(self.cwd, r, x.path) for r in (base, ours, theirs))
            if o is None or t is None:
                if b is not None and o != t and (o if t is None else t) != b:
                    left.append(x.path)                 # deleted on one side, changed on the other
                elif x.path in self.want and t is None:
                    self.want.pop(x.path)
                continue
            self._own(x, b, ((o, ours_task), (t, task)))
            if o == t or t == b:
                continue
            if o == b and x.path not in self.want:
                continue                                # only their side changed it: git took theirs
            try:
                rb, ro, rt = (x.records(v) if v is not None else {} for v in (b, o, t))
                if keep:
                    want = self._settled_by_hand(x, (b if b is not None else _empty(x), o, t), (rb, ro, rt))
                else:
                    want = expected_records(rb, self.want.get(x.path, ro), rt, strict=x.kind == "rows")
                text = None if keep else o if x.kind == "written" else x.merge(b if b is not None else _empty(x), o, t)
            except (ValueError, KeyError, TypeError, AttributeError, StopIteration) as exc:
                self.settled.append(f"{x.path}: a real conflict – {exc}")
                left.append(x.path)
                continue
            self.want[x.path] = want
            if x.blender and not self.can_write:
                if x.path in stopped:
                    self.settled.append(f"{x.path}: {NO_BLENDER}")
                    left.append(x.path)
                continue
            if text is not None and x.kind == "rows" and x.path not in stopped and not self._lost(x, want):
                continue                                # git's own clean merge (or a person's) holds everything
            if text is not None:
                _write(self.cwd, x.path, text)
                _git(self.cwd, "add", "--", x.path)
        return left

    def _own(self, x: Shared, base: str | None, sides: tuple) -> None:
        """Whose the new rows are – also of a file only one side changed: the next task may lose them."""
        for text, who in sides:
            if who and text != base:
                try:
                    old = x.records(base) if base is not None else {}
                    for name in x.records(text):
                        if name not in old:
                            self.owner.setdefault((x.path, name), who)
                except (Conflict, ValueError, KeyError, TypeError, AttributeError, StopIteration):
                    pass                                # a file that cannot be read is said where it is merged

    def own(self, base: str, head: str, task: str) -> None:
        """``head`` holds ``base`` already (no merge): the rows it adds are ``task``'s."""
        for x in LISTS:
            b, h = blob(self.cwd, base, x.path), blob(self.cwd, head, x.path)
            if h is not None:
                self._own(x, b, ((h, task),))

    @staticmethod
    def _settled_by_hand(x: Shared, texts: tuple, rows: tuple) -> dict:
        """What a merge a person settled has to list: all of both sides, as ever – only where they really conflict
        (one question, two answers) is the person's choice taken, whatever it is."""
        try:
            if x.merge:
                x.merge(*texts)
            return expected_records(*rows, strict=x.kind == "rows")
        except Conflict:
            return expected_records(*rows, person=True)

    def write_again(self) -> list[str]:
        """Run the commands of the written files both sides changed (side by side: ~20 s each with Blender). [] or why
        one could not be written."""
        todo = [x for x in WRITTEN if x.path in self.want and (self.can_write or not x.blender)]
        env = {k: v for k, v in os.environ.items() if k not in ("GH_TOKEN", "GITHUB_TOKEN")}     # no keys for them
        env["PYTHONIOENCODING"] = "utf-8"
        jobs, bad = [], []
        for x in todo:
            jobs.append((x, subprocess.Popen([python_for(x.blender), *x.command], cwd=self.cwd, env=env, stdout=subprocess.PIPE,
                                             stderr=subprocess.STDOUT, text=True, encoding="utf-8")))
        for x, p in jobs:
            try:
                said = p.communicate(timeout=300)[0]
            except subprocess.TimeoutExpired:
                p.kill()
                said = p.communicate()[0] + "\n(stopped after 5 min)"
            if p.returncode:
                bad.append(f"{x.path} could not be written again ({' '.join(x.command)}): "
                           + " | ".join((said or "").strip().splitlines()[-3:]))
            else:
                self.settled.append(f"{x.path}: written again ({' '.join(x.command)})")
        return bad

    def _lost(self, x: Shared, want: dict) -> list[str]:
        """What the listed file in the work tree lacks against ``want``."""
        try:
            with open(os.path.join(self.cwd, x.path), encoding="utf-8", newline="") as fh:
                return compare(want, x.records(fh.read()))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            return [f"cannot be read: {exc}"]

    def problems(self) -> list[tuple[str, str]]:
        """[(plain line, the task it is about or '')] – what the files in the work tree lost against both sides."""
        out = []
        for path, want in self.want.items():
            for line in self._lost(BY_PATH[path], want):
                who = next((t for (p, n), t in self.owner.items() if p == path and
                            (line.startswith(n + " ") or line.startswith(n + ":"))), "")
                out.append((f"{path}: {line}", who))
        return out


def _empty(x: Shared) -> str:
    return {merge_questions: "[\n]\n", merge_words: "| --- | --- |\n"}.get(x.merge, "{}")
