#!/usr/bin/env python3
"""The notes on the code's modules and what was learned the hard way, without reading them all (task 0880a).

    python3 tools/notes.py                      the areas, with the size of each
    python3 tools/notes.py --area cables        one area: docs/dev/cables.md + the notes of newer tasks on it
    python3 tools/notes.py core/liquid.py       the notes on a module (none: its own docstring, and who names it)
    python3 tools/notes.py undo handler         the notes that hold all these words

The notes stand in ``docs/dev/<area>.md`` and, one file per task, in ``tasks/layout/<task>.md`` with a line
``Area: <area>[, <area>]`` (``tasks/layout/README.md``). Nothing is put together by hand and no file is written here, so two
tasks never meet in one. Plain Python, no Blender.
"""
from __future__ import annotations

import argparse
import ast
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEV = "docs/dev"
LAYOUT = "tasks/layout"
MOST = 12_000                   # characters of notes printed for a word; what is over that is only named


def _read(root: str, path: str) -> str:
    with open(os.path.join(root, path), encoding="utf-8") as fh:
        return fh.read()


def _files(root: str, folder: str) -> list[str]:
    found = glob.glob(os.path.join(root, folder, "*.md"))
    return sorted(f"{folder}/{os.path.basename(p)}" for p in found if os.path.basename(p) != "README.md")


def areas(root: str = ROOT) -> dict[str, str]:
    """{area: its file}."""
    return {os.path.basename(p)[:-3]: p for p in _files(root, DEV)}


def areas_of(text: str) -> list[str]:
    """What a task's file says in its ``Area:`` line ([] = none)."""
    m = re.search(r"(?mi)^\W*area:\W*(.+)$", text)
    return re.findall(r"[a-z][a-z-]*", m.group(1).lower()) if m else []


def task_files(root: str = ROOT) -> dict[str, list[str]]:
    """{a task's file: the areas it names that exist}."""
    known = areas(root)
    return {p: [a for a in areas_of(_read(root, p)) if a in known] for p in _files(root, LAYOUT)}


NAME = r"[\w./-]*\w\.(?:py|js|yml|json|toml|ps1|bat)\b"


def blocks(text: str, layout: bool = False) -> list[tuple[int, str]]:
    """A file cut into its notes: (line number, text). A note starts at ``- `` in the first column or after an empty
    line; headings are no notes. An indented line after an empty line, and a code block, stay with the note before.
    ``layout`` = a task's own file: many are written like a list of files (``core/x.py    what it is``, in a code block or
    set in), so there a line that starts with a file's name starts a note too, but for the wrapped line of a ``- ``."""
    out: list[tuple[int, list[str]]] = []
    fresh, code = True, False
    for n, line in enumerate(text.splitlines(), 1):
        if layout and re.match(r" {0,8}" + NAME, line) and (code or not out or not out[-1][1][0].startswith("- ")):
            out.append((n, [line]))
            fresh = False
            continue
        if code or line.startswith("```"):
            code = not code if line.startswith("```") else code
            if out:
                out[-1][1].append(line)
            elif layout and line.strip() and not line.startswith("```"):
                out.append((n, [line]))
            continue
        if re.match(r"#{1,6} ", line) or not line.strip():
            fresh = True
            continue
        if line.startswith("- ") or (fresh and not line.startswith(" ")) or not out:
            out.append((n, []))
        out[-1][1].append(line)
        fresh = False
    return [(n, "\n".join(ls)) for n, ls in out]


def notes(root: str = ROOT) -> list[tuple[str, int, str]]:
    """Every note of the repository: (file, line, text); the tasks' own files last (the newest say)."""
    files = _files(root, DEV) + _files(root, LAYOUT)
    return [(p, n, t) for p in files for n, t in blocks(_read(root, p), p.startswith(LAYOUT))]


def head(text: str) -> str:
    """The file names (or the first bold words) a note starts with."""
    m = re.match(r"- \*\*(.+?)\*\*", text)
    if m:
        return m.group(1)
    m = re.match(r"(?:- |\s*)((?:`?" + NAME + r"`?[\s,+]*)+)", text)      # core/a.py b.py   or   `core/a.py` + `b.py`
    if m:
        return " ".join(m.group(1).replace("`", "").split()).rstrip(" ,+")
    m = re.match(r"- `(.+?)`", text)
    return m.group(1) if m else ""


def _is_module(word: str) -> bool:
    return bool(re.search(r"\.(py|js|yml|json|toml|ps1|bat)$", word)) or "/" in word


def about(module: str, root: str = ROOT) -> tuple[list, list]:
    """(the notes that start with this module's name, the others that name it). A folder in front of the name counts:
    ``core/air.py`` is not ``blender/air.py`` – unless only that one has a note."""
    folder, _, name = module.rstrip("/").rpartition("/")
    folder = folder.rpartition("/")[2]
    pat = re.compile(r"(?<![\w.])" + re.escape(name) + (r"(?![\w])" if "." in name else r"(?=/)"))
    found = [(p, n, t) for p, n, t in notes(root) if pat.search(t)]
    own = [x for x in found if pat.search(head(x[2]))]
    if folder:
        own = [x for x in own if re.search(r"(?<!\w)" + re.escape(folder) + "/", head(x[2]))] or own
    return own, [x for x in found if x not in own]


def with_words(words: list[str], root: str = ROOT) -> list:
    """The notes that hold every word (as the start of a word, capitals or not); those with one in their first bold
    words come first."""
    pats = [re.compile(r"(?<![^\W_])" + re.escape(w), re.I) for w in words]
    found = [x for x in notes(root) if all(p.search(x[2]) for p in pats)]
    return sorted(found, key=lambda x: -sum(bool(p.search(head(x[2]))) for p in pats))


def docstring(module: str, root: str = ROOT) -> tuple[str, str]:
    """(path, first paragraphs of the docstring) of a Python file named like this; ('', '') = there is none."""
    for base in ("", "fresing_render", "fresing_render/core", "fresing_render/blender", "tools", "tests"):
        path = "/".join(x for x in (base, module) if x)
        if module.endswith(".py") and os.path.isfile(os.path.join(root, path)):
            try:
                doc = ast.get_docstring(ast.parse(_read(root, path))) or ""
            except (SyntaxError, ValueError):
                doc = ""
            return path, doc[:1500]
    return "", ""


def _show(found: list, most: int = MOST) -> str:
    out, used = [], 0
    for p, n, t in found:
        if used and used + len(t) > most:
            first = head(t) or t.split("\n")[0][:90]
            out.append(f"[{p}:{n}] {first} … (not printed: read it there)")
        else:
            used += len(t)
            out.append(f"[{p}:{n}]\n{t}\n")
    return "\n".join(out)


def _places(found: list) -> str:
    return "\n".join(f"  {p}:{n}  {(head(t) or t.split(chr(10))[0])[:100]}" for p, n, t in found[:15])


def overview(root: str = ROOT) -> str:
    tasks = task_files(root)
    out = ["Area             size   notes of newer tasks"]
    for a, p in areas(root).items():
        more = [os.path.basename(f)[:-3] for f, named in tasks.items() if a in named]
        out.append(f"{a:15} {len(_read(root, p).encode()) / 1000:4.0f} KB  {', '.join(more)}")
    lost = [f for f, named in tasks.items() if not named]
    if lost:
        out.append("Without a line \"Area: <one of these>\" (still found by name or word): " + ", ".join(lost))
    return "\n".join(out + ["", "One area: --area <area>. One module or subject: notes.py <file or words>."])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("words", nargs="*", help="a module (core/liquid.py) or words")
    ap.add_argument("--area", help="print one area")
    args = ap.parse_args(argv)
    if args.area:
        known = areas(ROOT)
        if args.area not in known:
            print(f"No area \"{args.area}\". There are: {', '.join(known)}")
            return 1
        print(_read(ROOT, known[args.area]))
        for p, named in task_files(ROOT).items():
            if args.area in named:
                print(f"\n---- {p}\n\n{_read(ROOT, p)}")
        return 0
    if not args.words:
        print(overview(ROOT))
        return 0
    if len(args.words) == 1 and _is_module(args.words[0]):
        own, others = about(args.words[0], ROOT)
        if own:
            print(_show(own, 10 * MOST))
        else:
            path, doc = docstring(args.words[0], ROOT)
            print(f"No note starts with {args.words[0]}." + (f" Its own docstring ({path}):\n\n{doc}\n" if doc else ""))
        if others:
            print(f"Also named in {len(others)} other note(s):\n{_places(others)}")
        return 0 if own or others or docstring(args.words[0], ROOT)[0] else 1
    found = with_words(args.words, ROOT)
    if not found:
        print(f"No note holds {' + '.join(args.words)}. The areas: python3 tools/notes.py")
        return 1
    print(_show(found))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:                      # … | head
        sys.stderr.close()
