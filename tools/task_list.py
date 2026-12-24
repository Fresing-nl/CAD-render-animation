"""Task 0853: ``TASKS.md`` is merged row by row – every task moves its own row, so two finished tasks always meet there.

A row is known by its section (the heading above its table) and its number (a row without one: its first two cells):

  * a row one side added stays; a row one side changed takes that side; a row one side took out, and the other left
    alone, goes;
  * both changed it: cell by cell the side that changed the cell, and the **task's** words where both did. One took it
    out and the other changed it: the task's side again – but a row whose number that side has under **Done** stays out
    of the open list (a landed task never comes back), and a version number never turns back into "train";
  * rows somebody put between a table's names and its line (``| --- |``) go below the line.

A row without a number that a side rewrote is still that row when most of its words are the same. A file that is not
UTF-8 is refused (``parse`` raises ValueError), never taken for a list whose rows are all gone.

The text round the tables is merged as before (``words``: ``merge_train.merge_words_of``). ``lost`` compares the merged
list with both sides and their base in its own way; ``landed`` gives a task that lands its ONE row under Done with the
train's version. Used by ``merge_train.py`` (the train, ``--settle``, the merge driver, ``--queue``) and
``stamps.py --land``. Text in, text out: no git, no Blender. Line ends are ``\\n`` (a Windows editor's are turned).
"""
from __future__ import annotations

import difflib
import re
from collections import Counter
from dataclasses import dataclass, field

PATH = "TASKS.md"
DONE = "Done"
NUMBER = re.compile(r"P?\d{4}(?:[a-z][a-z0-9]*)?\Z")            # ci_status.TASK_NO, or a prep session's P0403
LINE = re.compile(r"^\|(\s*:?-{2,}:?\s*(\||$))+\s*$")            # | --- | --- |: dashes in every cell
SPOT = "\x01table "                                             # stands for a table in the text round the tables
TRAIN_WORD = re.compile(r"^\W*(?:(?:the |next |merge )*train\b(?!\s*\d)[^\d]*|next|)\W*\Z", re.I)
VERSION = re.compile(r"\d+\.\d+\.\d+")


@dataclass
class Table:
    name: str                                     # its section (a second table in one section: "Done 2")
    head: str
    line: str
    rows: dict = field(default_factory=dict)      # key -> the row's line as written, without its line end


def cells(row: str) -> list[str]:
    row = row.strip()
    row = row[1:] if row.startswith("|") else row
    row = row[:-1] if row.endswith("|") and not row.endswith("\\|") else row
    return re.split(r"(?<!\\)\|", row)


def _bare(row: str | None) -> list[str] | None:
    return None if row is None else [c.strip() for c in cells(row)]


def number(row: str) -> str:
    """The row's task number ('' = it has none)."""
    first = cells(row)[0].strip().strip("*~` ")
    return first if NUMBER.match(first) else ""


def _key(row: str, taken: dict) -> str:
    key = number(row) or " | ".join(c.strip() for c in cells(row)[:2])
    n, k = 1, key
    while k in taken:                             # the number stands twice in this table
        n += 1
        k = f"{key} #{n}"
    return k


def parse(text: str) -> tuple[str, dict[str, Table]]:
    """(the text with a ``SPOT`` line in place of every table, {section: Table})."""
    if text.startswith("\0"):                      # shared_lists.blob: the file is there, but not UTF-8
        raise ValueError("the file is not UTF-8 text – save it as UTF-8")
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out, tables, section, last, i = [], {}, "", None, 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("#"):
            section, last = ln.lstrip("#").split("(")[0].strip(), None
        if not ln.startswith("|"):
            if ln.strip():
                last = None
            out.append(ln)
            i += 1
            continue
        j = i
        while j < len(lines) and lines[j].startswith("|"):
            j += 1
        block, i = lines[i:j], j
        at = next((n for n, x in enumerate(block) if LINE.match(x)), None)
        if at in (None, 0):                       # no table of its own: rows behind a blank line in the table above
            if last is None or at == 0:
                out += block
                continue
            rows = block
        else:
            above = block[:at]
            head = next((x for x in above if not number(x)), above[0])
            name, n = section, 1
            while name in tables:
                n += 1
                name = f"{section} {n}"
            last = tables[name] = Table(name, head, block[at])
            above.remove(head)
            rows = above + block[at + 1:]
            out.append(SPOT + name)
        for row in rows:
            if not LINE.match(row):
                last.rows[_key(row, last.rows)] = row.rstrip()
    return "\n".join(out), tables


def join(text: str, tables: dict[str, Table]) -> str:
    out, used = [], set()
    for ln in text.split("\n"):
        name = ln[len(SPOT):] if ln.startswith(SPOT) else None
        if name is None:
            out.append(ln)
        elif name not in used and name in tables:
            used.add(name)
            t = tables[name]
            out += [t.head, t.line, *t.rows.values()]
    for name, t in tables.items():                # one side took its place away, a row of it stays: at the end
        if name not in used and t.rows:
            out[len(out) - (out[-1] == ""):] = ["", f"## {name}", "", t.head, t.line, *t.rows.values(), ""]
    return "\n".join(out)


def _pair(base: dict, *sides: dict) -> None:
    """A row without a number is known by its words: one a side rewrote gets the name it has in ``base`` again."""
    for name, tb in base.items():
        for side in (s[name] for s in sides if name in s):
            gone = [k for k, r in tb.rows.items() if not number(r) and k not in side.rows]
            for k in [k for k, r in side.rows.items() if not number(r) and k not in tb.rows]:
                alike = [(difflib.SequenceMatcher(None, tb.rows[g].split(), side.rows[k].split(), autojunk=False).ratio(), g) for g in gone]
                if alike and max(alike)[0] >= 0.6:
                    was = max(alike)[1]
                    gone.remove(was)
                    side.rows = {was if x == k else x: r for x, r in side.rows.items()}


def _row_order(base: dict, ours: dict, theirs: dict) -> list[str]:
    """Every row of the three once: in our order, or in theirs when only they put the rows in another one."""
    from shared_lists import _order
    b, o, t = list(base), list(ours), list(theirs)
    moved = lambda s, d: [k for k in s if k in base] != [k for k in b if k in d]
    return _order(b, t, o) if moved(t, theirs) and not moved(o, ours) else _order(b, o, t)


def _same(a: str | None, b: str | None) -> bool:
    return _bare(a) == _bare(b)


def _done(tables: dict) -> set[str]:
    return {number(r) for r in tables[DONE].rows.values()} - {""} if DONE in tables else set()


def _merged_row(table: str, b, o, t, side: str, done: tuple, clashes: list | None):
    """One row from three (None = not there). ``done``: the numbers under Done on (our, their) side."""
    if _same(o, t) or _same(b, t):
        return o
    if _same(b, o):
        return t
    own, other = (t, o) if side == "theirs" else (o, t)
    if o is None or t is None:
        if table != DONE and number(o or t) in done[0 if o is None else 1]:
            return None                                          # it moved to Done there: it never comes back
        if clashes is not None:
            clashes.append(f"{number(o or t) or (o or t)[:40]} under {table}")
        return own
    three = [cells(x) if x is not None else None for x in (b, own, other)]
    cb, cw, cr = three
    if len(cw) != len(cr) or cb is not None and len(cb) != len(cw):
        if clashes is not None:
            clashes.append(f"{number(own) or own[:40]} under {table}")
        return own
    got = []
    for n, (w, r) in enumerate(zip(cw, cr)):
        base = cb[n].strip() if cb is not None else None
        version = table == DONE and n == len(cw) - 1
        if w.strip() == r.strip() or r.strip() == base:
            got.append(w)
        elif w.strip() == base or version and TRAIN_WORD.match(w) and not TRAIN_WORD.match(r):
            got.append(r)
        else:
            if clashes is not None and not (version and TRAIN_WORD.match(r)):
                clashes.append(f"{number(own) or own[:40]} under {table}")
            got.append(w)
    return "|" + "|".join(got) + "|"


def merge(base: str, ours: str, theirs: str, words, side: str = "theirs", clashes: list | None = None) -> str:
    """The merged list. ``side`` = whose words win where both changed a cell ("theirs" / "ours": the task's side).
    ``words(base, ours, theirs)`` merges the text round the tables. ``clashes`` gets a line for every row in which both
    sides changed the same thing (a plain ``git merge`` leaves those to a person)."""
    from shared_lists import _order
    (sb, tb), (so, to), (st, tt) = (parse(x) for x in (base, ours, theirs))
    _pair(tb, to, tt)
    text = words(sb, so, st)
    done = _done(to), _done(tt)
    out = {}
    for name in _order(list(tb), list(to), list(tt)):
        if name not in to and name not in tt:
            continue
        three = [d.get(name) for d in (tb, to, tt)]
        rows = [t.rows if t else {} for t in three]
        b, o, t = three
        pick = lambda f: next(getattr(x, f) for x in ((t, o) if b and o and getattr(o, f) == getattr(b, f) else (o, t))
                              if x)
        got = Table(name, pick("head"), pick("line"))
        for k in _row_order(*rows):
            row = _merged_row(name, *(r.get(k) for r in rows), side, done, clashes)
            if row is not None:
                got.rows[k] = row
        out[name] = got
    return join(text, out)


def lost(base: str, ours: str, theirs: str, merged: str, by_hand: bool = False) -> list[str]:
    """What the merged list lost, in plain lines: a row neither side took out that is not there (in its section, or
    under Done), a row only one side changed that has other words. ``by_hand``: a person settled it – only a task
    number that stands nowhere any more. Also what no reader could settle: a row with other cells than its table's
    names (one side added a column), a number in more open tables than on either side (one side renamed a section)."""
    b, o, t, m = (parse(x)[1] for x in (base, ours, theirs, merged))
    _pair(b, o, t, m)
    out, done, anywhere = [], _done(m), {number(r) for x in m.values() for r in x.rows.values()}
    for name in list(o) + [n for n in t if n not in o]:
        rb, ro, rt, rm = (d[name].rows if name in d else {} for d in (b, o, t, m))
        for k in list(ro) + [k for k in rt if k not in ro]:
            if k in rb and (k not in ro or k not in rt):
                continue                                         # one side took it out
            row = ro.get(k, rt.get(k))
            who = f"the row of {number(row)}" if number(row) else f"the row '{k[:60]}'"
            if by_hand:
                if number(row) and number(row) not in anywhere:
                    out.append(f"{who} under {name} is lost")
            elif k not in rm:
                if name == DONE or number(row) not in done:
                    out.append(f"{who} under {name} is lost")
            else:
                one = [x[k] for x in (ro, rt) if k in x and not (k in rb and _same(x[k], rb[k]))]
                if len(one) == 1 and not _same(one[0], rm[k]):
                    out.append(f"{who} under {name} is not what the side that changed it has")
    if by_hand:
        return list(dict.fromkeys(out))
    whole = lambda tab, r: len(cells(r)) == len(cells(tab.head))
    for name, tab in m.items():
        for k, r in tab.rows.items():
            had = [whole(d[name], d[name].rows[k]) for d in (o, t) if name in d and k in d[name].rows]
            if had and all(had) and not whole(tab, r):
                out.append(f"{number(r) or k[:60]} under {name} has not the cells of its table (a column came or went)")
    tables = lambda d: Counter(n for s, x in d.items() if s != DONE for n in {number(r) for r in x.rows.values()} - {""})
    in_o, in_t, in_m = tables(o), tables(t), tables(m)
    for n in sorted(in_m):
        if in_m[n] > max(in_o[n], in_t[n]):
            out.append(f"the row of {n} stands in more tables than on either side (a section renamed, or the row moved?)")
    return list(dict.fromkeys(out))


def versions(changelog: str) -> dict[str, str]:
    """{task number: the version whose CHANGELOG heading names it} – the newest one."""
    out = {}
    for m in re.finditer(r"^## (\d+\.\d+\.\d+)\b(.*)$", changelog, re.M):
        for group in re.findall(r"\(([^()]*)\)", m.group(2)):
            for n in re.findall(r"\b\d{4}(?:[a-z][a-z0-9]*)?\b", group):
                out.setdefault(n, m.group(1))
    return out


def landed(text: str, tasks, version: str, changelog: str = "", titles: dict | None = None) -> str:
    """The list on main once ``tasks`` have landed with ``version`` ('' = none): each has one row, under Done, with the
    version in place of "train". A task that left no row under Done has its open row moved there. A row an earlier
    train left at "train" gets the number the CHANGELOG has for it. A list without a Done table stays as it is."""
    words, tables = parse(text)
    done = tables.get(DONE)
    if done is None:
        return text
    known, new = versions(changelog), {}
    width, first = len(cells(done.head)), _bare(done.head)[0]
    open_lists = [t for n, t in tables.items() if n != DONE and _bare(t.head)[0] == first]    # not the prep sessions
    for task in tasks:
        open_row = None
        for t in open_lists:
            for k in [k for k, r in t.rows.items() if number(r) == task]:
                open_row = open_row or t.rows[k]
                del t.rows[k]
        mine = [k for k, r in done.rows.items() if number(r) == task]
        for k in mine[1:]:
            del done.rows[k]
        if not mine:
            old = _bare(open_row) or []
            title = re.sub(r"(?<!\\)\|", r"\\|", (titles or {}).get(task) or "(no row in the list)")
            what = old[1] if len(old) > 1 else title
            if len(old) > 2 and old[-1].startswith("tasks/"):
                what += f"; {old[-1]}"
            new[task] = "| " + " | ".join(([task, what] + [""] * width)[:width - 1] + ["train"]) + " |"
    done.rows = {**new, **done.rows}
    for k, row in done.rows.items():
        c, n = cells(row), number(row)
        again = n in tasks and known.get(n) == version and VERSION.fullmatch(c[-1].strip())      # a claim lost: a new number
        word = re.search(r"\btrain\b", c[-1], re.I) if n in tasks else None      # "0.2.500, train": it landed before
        if len(c) != width or not (TRAIN_WORD.match(c[-1]) or again or word):
            continue
        if n in tasks:
            before = [] if again else [v for v in VERSION.findall(c[-1]) if v != version]
            c[-1] = f" {', '.join([*before, version or 'no version'])} "
        elif "train" in c[-1] and n in known:
            c[-1] = f" {known[n]} "
        done.rows[k] = "|" + "|".join(c) + "|"
    return join(words, tables)
