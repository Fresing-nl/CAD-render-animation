"""1051c: settle competing additions to four registries. Never execute the code being merged.

The parser identifies whole entries. Removing just the new ones (including their spacing)
must give the original file byte for byte. Splice their original source into that file, then
read the result again to check that each entry survived exactly once.
"""
from __future__ import annotations

import ast
import re
from collections import Counter, defaultdict
from dataclasses import dataclass

PYTHON = {"fresing_render/pccheck/lines": "line",
          "fresing_render/core/functions": "fn",
          "fresing_render/blender/tour_sets": "stop"}


def kind(path):
    if path == "docs/COMPANY-USE.md":
        return "table"
    directory, _, name = path.rpartition("/")
    if name.endswith(".py"):
        return PYTHON.get(directory)
    return None


@dataclass(frozen=True)
class Entry:
    key: tuple
    start: int                         # physical lines, zero based, end excluded
    end: int


def _id(call, positional):
    if any(k.arg is None for k in call.keywords) or any(isinstance(a, ast.Starred) for a in call.args):
        raise ValueError
    keys = [k.value for k in call.keywords if k.arg == "id"]
    if call.args:
        if not positional:
            raise ValueError
        keys.append(call.args[0])
    key, = keys
    if not isinstance(key, ast.Constant) or not isinstance(key.value, str) or not key.value.strip():
        raise ValueError
    return key.value


def _bindings(tree):
    """Top-level names a new decorated definition could hide."""
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            yield node.name
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                yield alias.asname or alias.name.split(".")[0]
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                yield from (v.id for v in ast.walk(target) if isinstance(v, ast.Name) and isinstance(v.ctx, ast.Store))


def _python(text, lines, family):
    tree = ast.parse(text)
    compile(tree, "<entries>", "exec", dont_inherit=True)
    registrations = {"tour_set", "stop"} if family == "stop" else {family}
    bindings = Counter(_bindings(tree))
    pending = {n for n in ast.walk(tree) if isinstance(n, ast.Call)
               and isinstance(n.func, ast.Name) and n.func.id in registrations}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.decorator_list:
            call = node.decorator_list[0]
            start, name = call.lineno - 1, node.name
        elif family != "line" and isinstance(node, ast.Expr):
            call = node.value
            start, name = node.lineno - 1, ""
        else:
            continue
        if call not in pending:
            continue
        pending.remove(call)
        tag = call.func.id
        if bool(name) != (tag in {"line", "tour_set"}) or name in registrations:
            raise ValueError
        if name and bindings[name] != 1:
            raise ValueError
        evaluated = [call, node.args, node.returns] if name else [call]
        if any(isinstance(n, ast.NamedExpr) for expr in evaluated if expr for n in ast.walk(expr)):
            raise ValueError
        if name and (len(node.decorator_list) != 1 or not lines[start].startswith(f"@{tag}(")):
            raise ValueError
        if not name and node.col_offset:
            raise ValueError
        # A second statement sharing the line is not part of this entry.
        tail = lines[node.end_lineno - 1].encode()[node.end_col_offset:].strip()
        if tail and not tail.startswith(b"#"):
            raise ValueError
        yield Entry((tag, _id(call, tag != "fn")), start, node.end_lineno)
    if pending:                        # a registration nested in another expression or statement
        raise ValueError


def _cells(line):
    if not line.endswith("|") or "\\|" in line:
        raise ValueError
    cells = [c.strip() for c in line[1:-1].split("|")]
    if len(cells) < 2 or not all(cells):
        raise ValueError
    return cells


def _tables(lines):
    header = fence = None
    for i, raw in enumerate(lines):
        line = raw.rstrip("\r\n")
        if "<!--" in line or "-->" in line:
            raise ValueError
        if fence:
            if line.strip() == fence:
                fence = None
            continue
        if line.lstrip().startswith(("```", "~~~")):
            fence = line.lstrip()[:3]
        if not line.startswith("|"):
            header = None
            continue
        cells = _cells(line)
        if header is None:
            header, first = cells, i
        elif len(header) != len(cells):
            raise ValueError
        elif i == first + 1:
            if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                raise ValueError
        else:
            key = cells[0]
            if header[0] == "#":
                if not re.fullmatch(r"[1-9][0-9]*", key):
                    raise ValueError
                key = int(key)
            yield Entry((tuple(header), key), i, i + 1)


@dataclass
class File:
    lines: list[str]
    entries: dict[tuple, Entry]

    def sources(self):
        return {k: self.lines[e.start:e.end] for k, e in self.entries.items()}


def _read(family, text):
    if re.search(r"\r(?!\n)|\x00|^(?:<{7}|>{7}|={7}|\|{7})", text, re.M):
        raise ValueError
    lines = re.findall(r"[^\n]*\n|[^\n]+", text)
    entries = _tables(lines) if family == "table" else _python(text, lines, family)
    found = {}
    for entry in entries:
        if entry.key in found:
            raise ValueError
        found[entry.key] = entry
    return File(lines, found)


def _additions(original, side, python):
    """Match unchanged lines exactly. Only skip a whole new entry and its surrounding spacing."""
    base, lines = original.lines, side.lines
    new = {e.start: e for k, e in side.entries.items() if k not in original.entries}
    if not new or not original.entries.keys() <= side.entries.keys():
        raise ValueError
    i = j = 0
    while i < len(lines):
        if i not in new and j < len(base) and lines[i] == base[j]:
            i += 1
            j += 1
            continue
        start = i
        while i < len(lines) and (not lines[i].strip() or (python and lines[i].startswith("#"))):
            i += 1
        if i not in new:
            raise ValueError
        first = new[i].key
        i = new[i].end
        while i < len(lines) and not lines[i].strip() and (j == len(base) or base[j] != lines[i]):
            i += 1
        yield j, first, "".join(lines[start:i])
    if j != len(base):
        raise ValueError


def _combine(original, a, b, python):
    blocks = defaultdict(list)
    for side in (a, b):
        groups = defaultdict(list)
        for at, key, source in _additions(original, side, python):
            groups[at].append((key, source))
        for at, group in groups.items():
            blocks[at].append((group[0][0], "".join(source for _, source in group)))
    lines = original.lines.copy()
    for at in sorted(blocks, reverse=True):
        # Preserve the order within each task. The first new id breaks ties between tasks.
        lines[at:at] = [source for _, source in sorted(blocks[at])]
    return "".join(lines)


def _gaps(old, side):
    """Previous original entry for each insertion. Git can align identical last lines
    and call even two competing insertions clean."""
    previous = None
    for key in side:
        if key in old:
            previous = key
        else:
            yield previous


def _settle(family, base, ours, theirs, git_text, clean):
    """Keep ordinary clean Git merges. For a conflict accept only two disjoint sets of additions."""
    try:
        if not base.strip():
            return None
        original, a, b = (_read(family, t) for t in (base, ours, theirs))
        old, left, right = original.sources(), a.sources(), b.sources()
        if (left.keys() & right.keys()) - old.keys():
            return None
        if clean and set(_gaps(old, left)).isdisjoint(_gaps(old, right)):
            # A clean text merge can still put a new entry inside a string or a code fence.
            actual = _read(family, git_text).sources()
            for key in old.keys() | left.keys() | right.keys() | actual.keys():
                # Git can combine edits to different lines of one entry. Require one
                # intact source, including for a deletion (None).
                before, ours_entry, theirs_entry = old.get(key), left.get(key), right.get(key)
                if ours_entry != before and theirs_entry != before and ours_entry != theirs_entry:
                    return None
                if actual.get(key) != (theirs_entry if ours_entry == before else ours_entry):
                    return None
            return git_text
        result = _combine(original, a, b, family != "table")
        if _read(family, result).sources() == left | right:
            return result
    except (ValueError, SyntaxError, RecursionError, OverflowError):
        pass
    return None


def merge(path, base, ours, theirs, git_hunks):
    """None outside the allowlist. Otherwise return (text, conflicts left) to the driver."""
    family = kind(path)
    if not family:
        return None
    text, size, clean = git_hunks(base, ours, theirs)
    result = _settle(family, base, ours, theirs, text, clean)
    if result is not None:
        return result, 0
    if clean:
        # A semantic conflict has no Git markers. Keep both inputs visible, including
        # when this result becomes the common ancestor of another merge.
        def section(mark, label, content):
            return mark * size + " " + label + "\n" + content + ("" if content.endswith("\n") else "\n")

        text = (section("<", "ours", ours) + section("|", "base", base) + "=" * size + "\n"
                + theirs + ("" if theirs.endswith("\n") else "\n") + ">" * size + " theirs\n")
    return text, 1
