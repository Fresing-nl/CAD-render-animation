"""Task 0584c: the version written at merge time, not while building.

A branch never raises the version, never writes a CHANGELOG heading and never guesses a version stamp:
  * a new function entry, PC-check line, tour set or tour stop says ``since="next"`` (a PC-check line's third
    argument ``"next"``, a new set ``added="next"``); a function made visibly better ``changed="next"``;
  * a test tour set's ``changed=`` is NOT written by hand: the land step works it out from the set's fingerprint
    against main's record (tools/tour_versions.py) and writes ``tests/data/tour_versions.json``;
  * the What's new text goes into ``changes/<task>.md`` – first line ``# <title>``, then the lines as in CHANGELOG.md.

After the version claim (``tools/ci_status.py --claim``), ``--land`` does what a session did by hand:
merge ``origin/main`` (the counts driver installed, the counts summed again), then write the claimed version into both
version files, every ``"next"`` stamp, every stamp the branch wrote with a number newer than where it left main (a
guess, or the number of an earlier claim it lost), the CHANGELOG section from the fragment(s) (the fragment is
deleted), the tour sets' ``changed=`` / ``added=`` and the tour record; one commit; one push (``--no-push``: not).
It checks before it writes anything: a claim with a version needs What's new (a ``changes/`` file, or the CHANGELOG
heading of an older branch); a ``no version`` claim may hold no ``"next"``, no ``changes/`` file, no own heading.
Merging main stops on a conflict (exit 4, git's list): settle it, commit the merge, run ``--land`` again.

    python3 tools/stamps.py --check                 # "next" stamps and fragments in this tree (no writing)
    python3 tools/stamps.py --land [--version V]    # after the claim: merge main + write the numbers + commit + push
    python3 tools/stamps.py --to-next               # once, for a branch made before 0584c: its own numbers -> "next"

Exit codes of --land: 0 landed (or nothing to write), 2 refused (the message says why), 3 no claim, 4 conflicts,
5 the push failed.

No Blender: plain Python 3.10+.
"""
from __future__ import annotations

import argparse
import ast
import datetime as _dt
import glob
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.dirname(os.path.abspath(__file__))
for _p in (ROOT, TOOLS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

NEXT = "next"
VERSION = re.compile(r"\d+\.\d+\.\d+\Z")
INIT = "fresing_render/__init__.py"
MANIFEST = "fresing_render/blender_manifest.toml"
VERSION_LINES = {INIT: re.compile(r'(?m)^(__version__\s*=\s*")([^"]+)(")'),
                 MANIFEST: re.compile(r'(?m)^(version\s*=\s*")([^"]+)(")')}
CHANGES = "changes"
CHANGELOG = "CHANGELOG.md"
FRAGMENT = re.compile(r"(?P<task>\d{4}(?:[a-z][a-z0-9]*)?)\.md\Z")
#: the files that carry stamps, as globs below the repository's root
STAMP_FILES = ("fresing_render/core/functions/*.py", "fresing_render/pccheck/*.py", "fresing_render/pccheck/lines/*.py",
               "fresing_render/blender/tour.py", "fresing_render/blender/tour_sets/*.py")
#: call name -> its stamp words (keyword arguments); ``line`` also takes ``since`` as its third argument
CALLS = {"fn": ("since", "changed"), "line": ("since",), "stop": ("since", "changed"),
         "tour_set": ("added", "changed")}
POSITIONAL = {"line": {2: "since"}}


@dataclass
class Stamp:
    path: str          # relative to the root
    call: str          # fn / line / stop / tour_set
    word: str          # since / changed / added
    value: str
    lineno: int        # 1-based, of the string constant
    col: int           # byte offsets of the string constant (quotes included)
    end_lineno: int
    end_col: int
    ident: str = ""    # the first argument (an id) or id=, when it is a plain string


def _name(func) -> str:
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return ""


def find_stamps(src: str, path: str = "", shared: dict | None = None) -> list[Stamp]:
    """Every version stamp of the calls in CALLS whose value is a plain string. ``shared``: names another file
    defines (``tour.py``'s ``HUB_SET``, imported by the set files), for the ids."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return []
    names = dict(shared or {})
    names.update({t.id: n.value.value for n in tree.body if isinstance(n, ast.Assign)
             and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)
             for t in n.targets if isinstance(t, ast.Name)})
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = _name(node.func)
        if name not in CALLS:
            continue
        ident = ""
        if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
            ident = node.args[0].value
        elif node.args and isinstance(node.args[0], ast.Name):
            ident = names.get(node.args[0].id, "")
        for k in node.keywords:
            if k.arg == "id" and isinstance(k.value, ast.Constant) and isinstance(k.value.value, str):
                ident = k.value.value
        found = [(k.arg, k.value) for k in node.keywords if k.arg in CALLS[name]]
        found += [(w, node.args[i]) for i, w in POSITIONAL.get(name, {}).items() if len(node.args) > i]
        for word, v in found:
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                out.append(Stamp(path, name, word, v.value, v.lineno, v.col_offset, v.end_lineno, v.end_col_offset,
                                 ident))
    return sorted(out, key=lambda s: (s.lineno, s.col))


def set_values(src: str, changes: list[tuple[Stamp, str]]) -> str:
    """``src`` with each stamp's string constant replaced by the new value (offsets are bytes, as ast gives them)."""
    lines = src.encode("utf-8").splitlines(keepends=True)
    starts = [0]
    for ln in lines:
        starts.append(starts[-1] + len(ln))
    data = b"".join(lines)
    for st, value in sorted(changes, key=lambda c: (c[0].lineno, c[0].col), reverse=True):
        a, b = starts[st.lineno - 1] + st.col, starts[st.end_lineno - 1] + st.end_col
        q = data[a:a + 1]
        new = (q + value.encode() + q) if q in (b'"', b"'") and data[b - 1:b] == q and q.decode() not in value \
            and "\\" not in value else json.dumps(value).encode()           # the source's own quote kept (breaker)
        data = data[:a] + new + data[b:]
    return data.decode("utf-8")


def stamp_paths(root: str = ROOT) -> list[str]:
    out = []
    for g in STAMP_FILES:
        out += [os.path.relpath(p, root).replace(os.sep, "/") for p in sorted(glob.glob(os.path.join(root, g)))]
    return out


def _read(root: str, rel: str) -> str:
    with open(os.path.join(root, rel), encoding="utf-8", newline="") as fh:      # line endings kept (breaker, 0584c)
        return fh.read()


def _write(root: str, rel: str, text: str) -> None:
    with open(os.path.join(root, rel), "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


TOUR_PY = "fresing_render/blender/tour.py"


def _constants(src: str) -> dict:
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return {}
    return {t.id: n.value.value for n in tree.body if isinstance(n, ast.Assign)
            and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)
            for t in n.targets if isinstance(t, ast.Name)}


def all_stamps(root: str = ROOT) -> list[Stamp]:
    paths = stamp_paths(root)
    shared = _constants(_read(root, TOUR_PY)) if TOUR_PY in paths else {}
    out = []
    for rel in paths:
        out += find_stamps(_read(root, rel), rel, shared)
    return out


def vtuple(v: str) -> tuple:
    return tuple(int(x) for x in v.split(".")) if VERSION.match(v or "") else ()


# ---------------------------------------------------------------------------------------------- fragments

def read_fragment(text: str) -> tuple[str, str]:
    """(title, body) of a ``changes/<task>.md``: first non-empty line ``# <title>``, the rest the lines."""
    lines = text.replace("\r\n", "\n").split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    if not lines or not re.match(r"#\s+\S", lines[0]):
        raise ValueError("a changes/ file starts with '# <title>' (one line), then the What's new lines")
    title = lines[0].lstrip("#").strip()
    body = "\n".join(lines[1:]).strip("\n")
    if not body.strip():
        raise ValueError("a changes/ file needs at least one line under its title")
    if re.search(r"(?m)^#{1,2} ", body):
        raise ValueError("no '#' or '##' headings under the title (CHANGELOG.md uses them for versions)")
    return title, body


def fragment_files(root: str = ROOT) -> dict[str, str]:
    """{task: path} of every ``changes/<task>.md`` (README.md and other names left out)."""
    out = {}
    for p in sorted(glob.glob(os.path.join(root, CHANGES, "*.md"))):
        m = FRAGMENT.match(os.path.basename(p))
        if m:
            out[m.group("task")] = p
    return out


def fragments(root: str = ROOT) -> dict[str, tuple[str, str]]:
    """{task: (title, body)} of every ``changes/<task>.md``; a broken one raises ValueError naming its file."""
    out = {}
    for task, p in fragment_files(root).items():
        try:
            out[task] = read_fragment(open(p, encoding="utf-8").read())
        except ValueError as exc:
            raise ValueError(f"{CHANGES}/{task}.md: {exc}") from None
    return out


def fragment_problems(root: str = ROOT) -> list[str]:
    """One line per ``changes/`` file that cannot be read as a fragment."""
    out = []
    for task, p in fragment_files(root).items():
        try:
            read_fragment(open(p, encoding="utf-8").read())
        except ValueError as exc:
            out.append(f"{CHANGES}/{task}.md: {exc}")
    return out


def own_headings(text: str, main_text: str) -> list[str]:
    """The version headings of ``text`` (a branch's CHANGELOG.md) that main's lacks, as whole lines."""
    have = set(HEADING_LINE.findall(main_text))
    return [h for h in HEADING_LINE.findall(text) if h not in have]


HEADING_LINE = re.compile(r"(?m)^## \d+\.\d+\.\d+ .*$")


def heading_date(today: _dt.date) -> str:
    return f"{today.day} {today.strftime('%b')} {today.year}"


def changelog_section(version: str, today: _dt.date, entries: list[tuple[str, str, str]]) -> str:
    """One version's section. ``entries`` = [(task, title, body)]. One task: today's heading
    ``## V – date – title (task NNNN)``; several (0584d's train): the titles joined, a ``### title (task NNNN)`` each."""
    if len(entries) == 1:
        task, title, body = entries[0]
        return f"## {version} – {heading_date(today)} – {title} (task {task})\n\n{body}\n"
    head = " · ".join(f"{t} ({k})" for k, t, _ in entries)
    parts = [f"## {version} – {heading_date(today)} – {head}\n"]
    for task, title, body in entries:
        parts.append(f"### {title} (task {task})\n\n{body}\n")
    return "\n".join(parts)


def add_changelog(text: str, section: str) -> str:
    """Put ``section`` above the first version heading (below the file's own head)."""
    m = re.search(r"(?m)^## ", text)
    at = m.start() if m else len(text)
    return text[:at] + section + "\n" + text[at:]


def renumber_changelog(text: str, main_text: str, version: str) -> tuple[str, int]:
    """Headings this branch added (a heading line main's CHANGELOG lacks) get ``version`` – a claim lost and taken
    again. Main's own sections stay, even one with the same number."""
    have = set(re.findall(r"(?m)^## \d+\.\d+\.\d+ .*$", main_text))
    n = 0

    def sub(m):
        nonlocal n
        if m.group(0) in have or m.group(1) == version:
            return m.group(0)
        n += 1
        return f"## {version} {m.group(2)}"
    return re.sub(r"(?m)^## (\d+\.\d+\.\d+) (.*)$", sub, text), n


# ---------------------------------------------------------------------------------------------- git

def git(*args, cwd: str = ROOT, check: bool = True) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout


def show(ref: str, rel: str, cwd: str = ROOT) -> str:
    r = subprocess.run(["git", "show", f"{ref}:{rel}"], cwd=cwd, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def version_of(text: str, rel: str = MANIFEST) -> str:
    m = VERSION_LINES[rel].search(text)
    return m.group(2) if m else ""


# ---------------------------------------------------------------------------------------------- the rules

def ref_stamps(ref: str, cwd: str = ROOT) -> dict:
    """{(call, id, word): {values}} of the stamps at a commit (a set: one key can stand twice – the same id in two
    files, an id the reader cannot resolve; breaker, task 0584c)."""
    import fnmatch
    names = git("ls-tree", "-r", "--name-only", ref, cwd=cwd).split()
    shared = _constants(show(ref, TOUR_PY, cwd))
    out = {}
    for rel in names:
        if any(fnmatch.fnmatch(rel, g) for g in STAMP_FILES):
            for st in find_stamps(show(ref, rel, cwd), rel, shared):
                out.setdefault((st.call, st.ident, st.word), set()).add(st.value)
    return out


def fork_version(ref: str = "HEAD", main_ref: str = "origin/main", cwd: str = ROOT) -> str:
    """The version where the branch first left main: the parent of its oldest commit that main lacks."""
    first = git("rev-list", "--reverse", "--first-parent", ref, f"^{main_ref}", cwd=cwd).split()
    if not first:
        return version_of(show(main_ref, MANIFEST, cwd))
    return version_of(show(f"{first[0]}^", MANIFEST, cwd))


def own_stamps(root: str, main_ref: str, since_v: str, cwd: str | None = None) -> list[Stamp]:
    """The stamps this tree holds that the branch wrote: not as main has them (by call, id and word), and either
    ``"next"`` or a number newer than ``since_v`` (the version where the branch left main – so a guess, or the number
    of a claim it lost, is found even after main has passed it). A stamp main already has stays."""
    cwd = cwd or root
    base = ref_stamps(main_ref, cwd)
    floor = vtuple(since_v)
    out = []
    for st in all_stamps(root):
        if st.value in base.get((st.call, st.ident, st.word), ()):
            continue
        if st.value == NEXT or (vtuple(st.value) and floor and vtuple(st.value) > floor):
            out.append(st)
    return out


PACKAGE = "fresing_render"
WORDS = ("since", "changed", "added")


def backstop(root: str = ROOT) -> list[tuple[str, int, str]]:
    """Every ``since=`` / ``changed=`` / ``added=`` keyword (or a plain assignment to such a name) set to ``"next"`` and
    every ``line(…)`` whose third argument is ``"next"`` in any .py file under fresing_render/ – also outside STAMP_FILES
    and the calls the land step knows: [(path, line, what)]. Read from the code (ast), so a docstring or a comment that
    names ``since="next"`` does not count (breaker, task 0584c); a file that does not parse counts as one."""
    out = []
    base = os.path.join(root, PACKAGE)

    def is_next(v):
        return isinstance(v, ast.Constant) and v.value == NEXT
    for d, dirs, files in os.walk(base):
        dirs[:] = sorted(x for x in dirs if x != "__pycache__")
        for name in sorted(files):
            if not name.endswith(".py"):
                continue
            p = os.path.join(d, name)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            try:
                text = open(p, encoding="utf-8").read()
            except (OSError, UnicodeDecodeError):
                continue
            if "next" not in text:
                continue
            try:
                tree = ast.parse(text)
            except SyntaxError as exc:
                out.append((rel, exc.lineno or 0, "a file that does not parse (its stamps cannot be read)"))
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    for k in node.keywords:
                        if k.arg in WORDS and is_next(k.value):
                            out.append((rel, k.value.lineno, f'{k.arg}="next"'))
                    if _name(node.func) == "line" and len(node.args) > 2 and is_next(node.args[2]):
                        out.append((rel, node.args[2].lineno, 'line(…, "next")'))
                elif isinstance(node, (ast.Assign, ast.AnnAssign)) and is_next(node.value):
                    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                    for tg in targets:
                        if isinstance(tg, ast.Name) and tg.id in WORDS:
                            out.append((rel, node.value.lineno, f'{tg.id} = "next"'))
    return sorted(set(out))


def next_problems(root: str = ROOT) -> list[str]:
    """One line per ``"next"`` stamp left and per fragment left: what main and a raised push must never hold. The
    backstop adds any ``"next"`` the land step does not know (another call, another file)."""
    known = all_stamps(root)
    out = [f"{s.path}:{s.lineno}: {s.call}({s.ident!r}) {s.word}=\"next\" – the land step writes the version"
           for s in known if s.value == NEXT]
    seen = {(s.path, s.lineno) for s in known if s.value == NEXT}
    out += [f"{path}:{ln}: {what} where tools/stamps.py does not write it – put the version in by hand, or teach "
            "stamps.CALLS / STAMP_FILES the call" for path, ln, what in backstop(root) if (path, ln) not in seen]
    out += [f"{CHANGES}/{t}.md is still there – the land step turns it into the CHANGELOG section"
            for t in fragment_files(root)]
    return out


def tour_set_stamps(root: str, main_record: dict, version: str) -> list[tuple[str, str, str]]:
    """[(set id, word, how)] the land step writes: a set not in main's record gets ``added=``; one whose fingerprint
    differs gets ``changed=`` (``how``: "set" an existing keyword, "insert" a new one)."""
    import tour_versions
    fps = tour_versions.current(root)
    out = []
    for sid, f in fps.items():
        old = main_record.get(sid)
        if old is None:
            if f["added"] != version:
                out.append((sid, "added", "set" if f["added"] else "insert"))
        elif old.get("fp") != f["fp"] and f["changed"] != version:
            out.append((sid, "changed", "set" if f["changed"] else "insert"))
    return out


def _insert_keyword(src: str, call_line: int, call_col: int, word: str, value: str) -> str:
    """Add ``word="value"`` to the call that starts at (line, col): after its last keyword among added/changed, else
    after its last argument before ``order=``."""
    tree = ast.parse(src)
    call = next(n for n in ast.walk(tree) if isinstance(n, ast.Call) and n.lineno == call_line
                and n.col_offset == call_col)
    anchor = next((k for k in reversed(call.keywords) if k.arg in ("changed", "added")), None)
    if anchor is None:
        anchor = call.args[-1] if call.args else call.keywords[0]
        node = anchor
    else:
        node = anchor.value
    lines = src.encode("utf-8").splitlines(keepends=True)
    starts = [0]
    for ln in lines:
        starts.append(starts[-1] + len(ln))
    at = starts[node.end_lineno - 1] + node.end_col_offset
    data = b"".join(lines)
    return (data[:at] + f', {word}="{value}"'.encode() + data[at:]).decode("utf-8")


def write_tour_sets(root: str, main_record: dict, version: str) -> list[str]:
    """Write ``changed=`` / ``added=`` of the sets that changed against main's record; returns the set ids."""
    from fresing_render.core import tour_files
    todo = tour_set_stamps(root, main_record, version)
    if not todo:
        return []
    by = {sid: (word, how) for sid, word, how in todo}
    blender = os.path.join(root, "fresing_render", "blender")
    srcs = tour_files.sources(os.path.join(blender, "tour.py"))
    info = tour_files.read(srcs)                   # all files at once: a set file's id may be tour.py's HUB_SET
    done = []
    for name, src in srcs:
        rel = f"fresing_render/blender/{name}"
        hits = [s for s in info["sets"] if s["id"] in by and s["file"] == name]
        if not hits:
            continue
        # one at a time, last in the file first, so offsets stay right
        for st_set in sorted(hits, key=lambda x: (x["deco"].lineno, x["deco"].col_offset), reverse=True):
            word, how = by[st_set["id"]]
            deco = st_set["deco"]
            st = next((x for x in find_stamps(src, rel) if x.call == "tour_set" and x.word == word
                       and deco.lineno <= x.lineno <= deco.end_lineno), None)
            if st is not None:            # also an empty changed="" (breaker, task 0584c: no second keyword)
                src = set_values(src, [(st, version)])
            else:
                src = _insert_keyword(src, deco.lineno, deco.col_offset, word, version)
            done.append(st_set["id"])
        _write(root, rel, src)
    return sorted(done)


def write_record(root: str) -> None:
    import tour_versions
    fps = tour_versions.current(root)
    os.makedirs(os.path.dirname(os.path.join(root, tour_versions.RECORD)), exist_ok=True)
    with open(os.path.join(root, tour_versions.RECORD), "w", encoding="utf-8") as fh:
        json.dump(tour_versions.as_record(fps), fh, indent=1, sort_keys=True)
        fh.write("\n")


# ---------------------------------------------------------------------------------------------- land

@dataclass
class Landed:
    version: str
    stamps: int
    sets: list
    changelog: str            # "fragment" / "renumbered" / "none"
    fragments: list


def stamp(root: str, version: str, *, since_v: str, main_ref: str, today: _dt.date, cwd: str | None = None,
          no_version: bool = False) -> Landed:
    """Write the numbers into the working tree (no merge, no commit): the version files, the branch's own stamps, the
    tour sets and record, the CHANGELOG. ``main_ref``: main as merged into this tree; ``since_v``: the version where
    the branch first left main (``fork_version``)."""
    cwd = cwd or root
    if no_version:
        left = next_problems(root)
        if left:
            raise ValueError("a 'no version' claim cannot land 'next' stamps or a changes/ file:\n  " + "\n  ".join(left))
        import tour_versions
        main_record = tour_versions.read_record(show(main_ref, tour_versions.RECORD, cwd))
        sets = sorted(sid for sid, f in tour_versions.current(root).items()
                      if sid not in main_record or main_record[sid].get("fp") != f["fp"])
        if sets:
            raise ValueError("a 'no version' claim cannot change a test tour set (it needs a version for What's new): "
                             + ", ".join(sets))
        return Landed("", 0, [], "none", [])
    for rel, rx in VERSION_LINES.items():
        _write(root, rel, rx.sub(lambda m: m.group(1) + version + m.group(3), _read(root, rel), count=1))
    mine = own_stamps(root, main_ref, since_v, cwd)
    by_file: dict[str, list] = {}
    for st in mine:
        if st.value != version:
            by_file.setdefault(st.path, []).append((st, version))
    for rel, ch in by_file.items():
        _write(root, rel, set_values(_read(root, rel), ch))
    import tour_versions
    main_record = tour_versions.read_record(show(main_ref, tour_versions.RECORD, cwd))
    sets = write_tour_sets(root, main_record, version)
    write_record(root)
    frs = fragments(root)
    text = _read(root, CHANGELOG)
    how = "none"
    if frs:
        text = add_changelog(text, changelog_section(version, today, [(t, a, b) for t, (a, b) in frs.items()]))
        for t in frs:
            os.remove(os.path.join(root, CHANGES, f"{t}.md"))
        how = "fragment"
    else:
        text, n = renumber_changelog(text, show(main_ref, CHANGELOG, cwd), version)
        if n:
            how = "renumbered"
    _write(root, CHANGELOG, text)
    return Landed(version, sum(len(v) for v in by_file.values()), sets, how, sorted(frs))


def amsterdam_today() -> _dt.date:
    try:
        import ci_status
        return ci_status.amsterdam(_dt.datetime.now(_dt.timezone.utc)).date()
    except Exception:
        return _dt.date.today()


def claimed_version(task: str, branch: str, cwd: str = ROOT) -> str:
    import ci_status
    text = show("origin/main", ci_status.MERGING, cwd)
    for c in ci_status.read_claims(text):
        if ci_status.is_me(c, task, branch):
            return c["version"]
    return ""


def conflicts(root: str = ROOT) -> list[str]:
    return git("diff", "--name-only", "--diff-filter=U", cwd=root, check=False).split()


def _conflict_message(files: list[str]) -> str:
    msg = ("Merging main left conflicts in:\n  " + "\n  ".join(files or ["(git named none)"]) +
           "\nSettle them, commit the merge (git add <files>; git commit --no-edit), then run --land again: it goes "
           "on at the numbers.")
    if "docs/USER-GUIDE.md" in files:
        msg += ("\ndocs/USER-GUIDE.md: your branch edited the old guide – run python3 tools/guide_carry.py (it carries "
                "your edits into docs/guide/, task 0537b), then commit the merge.")
    return msg


def preflight(root: str, main_ref: str, version: str, cwd: str | None = None) -> list[str]:
    """What --land refuses, read before it writes anything (the tree as it is, main as on the remote)."""
    cwd = cwd or root
    problems = fragment_problems(root)
    if problems:
        return problems
    frs = fragment_files(root)
    own = own_headings(_read(root, CHANGELOG), show(main_ref, CHANGELOG, cwd))
    if version == "no version":
        left = next_problems(root)
        if left or own:
            return (["a 'no version' claim cannot land \"next\" stamps, a changes/ file or a CHANGELOG heading of its "
                     "own – claim with a version (drop --no-version), or take them out:"]
                    + [f"  {x}" for x in left] + [f"  CHANGELOG.md: {h}" for h in own])
        return []
    if not frs and not own:
        return ["no What's new for this version: write changes/<task>.md – first line '# <title>', then the lines as "
                "in CHANGELOG.md (changes/README.md) – commit it, then run --land again"]
    if frs and own:
        return ["both a changes/ file and a CHANGELOG heading main lacks (" + "; ".join(own) + "): keep one – "
                "python3 tools/stamps.py --to-next moves the heading into changes/"]
    if len(own) > 1:
        return ["CHANGELOG.md has more than one heading main lacks (" + "; ".join(own) + "): keep only this task's"]
    return []


def written_problems(root: str) -> list[str]:
    """After the numbers are written: a ``"next"`` or fragment left (``next_problems``, with its backstop), and every
    changed .py file that Python cannot compile (a keyword twice)."""
    out = next_problems(root)
    for rel in git("diff", "--name-only", cwd=root, check=False).split():
        if rel.endswith(".py") and os.path.exists(os.path.join(root, rel)):
            try:
                compile(_read(root, rel), rel, "exec")
            except SyntaxError as exc:
                out.append(f"{rel}:{exc.lineno}: {exc.msg}")
    return out


LOST = ("Put it back in – or, when it was taken out on purpose, run it again with --as-merged and say why in the report.")


def _task_of(branch: str) -> str:
    import ci_status
    return ci_status.task_of_branch(branch)


def land(args, root: str = ROOT) -> int:
    import merge_train
    import shared_lists
    if os.path.exists(os.path.join(root, git("rev-parse", "--git-dir", cwd=root).strip(), "MERGE_HEAD")):
        merge_train.settle(root)                           # task 0792: the lists every task writes again
        print(_conflict_message(conflicts(root)))
        return 4
    if git("status", "--porcelain", "--untracked-files=no", cwd=root).strip():
        print("The working tree has changes: commit or stash them first.")
        return 2
    git("fetch", "-q", "origin", "main:refs/remotes/origin/main", cwd=root)
    branch = git("rev-parse", "--abbrev-ref", "HEAD", cwd=root).strip()
    if branch in ("HEAD", "main"):
        print(f"--land runs on the task's own branch, not on {'a detached HEAD' if branch == 'HEAD' else 'main'}.")
        return 2
    version = args.version
    if not version:
        import ci_status
        task = args.task or ci_status.task_of_branch(branch)
        version = claimed_version(task, branch, root)
        if not version:
            print(f"Task {task or '?'} holds no version claim on main: claim first (CLAUDE.md section 2)"
                  + ("" if task else "; on a branch not named task/NNNN-… give --task NNNN") + ".")
            return 3
    if version != "no version" and not VERSION.match(version):
        print(f"'{version}' is not a version like 0.2.47")
        return 2
    refused = preflight(root, "origin/main", version)
    if refused:
        print("Not landed – nothing was written:\n" + "\n".join(refused))
        return 2
    main_sha = git("rev-parse", "origin/main", cwd=root).strip()
    lists = shared_lists.Expected(root)                    # task 0792: the lists every task writes again
    as_merged = getattr(args, "as_merged", False)
    lost = shared_lists.lost_by_hand(root, "HEAD", "origin/main")         # in merges of main this branch made before
    if lost:
        print(("Left out on purpose (--as-merged):\n" if as_merged else
               "Not landed – a merge of main on this branch lost (nothing was written):\n") + "\n".join(lost[:12])
              + ("" if as_merged else "\n" + LOST))
        if not as_merged:
            return 2
    if subprocess.run(["git", "merge-base", "--is-ancestor", "origin/main", "HEAD"], cwd=root).returncode:
        merge_train.install_driver(root)
        head = git("rev-parse", "HEAD", cwd=root).strip()
        r = subprocess.run(["git", "merge", "--no-edit", "origin/main"], cwd=root, capture_output=True, text=True)
        if r.returncode and not conflicts(root):
            print("git merge failed:\n" + (r.stderr or r.stdout)[-800:])
            return 2
        clash = lists.add(shared_lists.bases(root, head, main_sha), head, main_sha)
        gone = merge_train.settle_tasks(root, head, main_sha, "ours")         # task 0853: TASKS.md row by row
        lists.settled += gone
        clash += gone
        files = conflicts(root)
        if files:
            print("\n".join(lists.settled + [_conflict_message(files)]))
            return 4
        if clash:                          # git called it clean, a list did not: the merge is undone, a person makes it
            git("reset", "-q", "--hard", head, cwd=root)
            print("Not landed – git merged these without a conflict, but a row is lost or both sides changed it:\n"
                  + "\n".join(lists.settled) + "\nMerge origin/main yourself, settle the row, commit, then --land again.")
            return 4
        if r.returncode:
            git("commit", "-q", "--no-edit", cwd=root)
        elif git("diff", "--cached", "--name-only", cwd=root).strip():
            git("commit", "-q", "--amend", "--no-edit", cwd=root)
    else:                                  # main is in already: the newest merge of it is only compared, not redone
        made = shared_lists.merges_of(root, "HEAD", "origin/main")[:1]
        for lists.made, ours, theirs in made:
            lists.add(shared_lists.bases(root, ours, theirs), ours, theirs, person=True)
    recounted = []
    if git("rev-parse", "-q", "--verify", "HEAD^2", cwd=root, check=False).strip() == main_sha:
        recounted = merge_train.recount_merge(root)        # the counts of a merge git called clean (task 0584a)
    since_v = fork_version("HEAD", "origin/main", cwd=root)
    titles = merge_train._titles(root, [args.task or _task_of(branch)])
    try:
        landed = stamp(root, version if version != "no version" else "", since_v=since_v, main_ref="origin/main",
                       today=amsterdam_today(), cwd=root, no_version=version == "no version")
    except ValueError as exc:
        git("checkout", "--", ".", cwd=root, check=False)
        print(f"Not landed:\n{exc}" + ("\n(The merge of main is committed on this branch, not pushed.)"
                                       if git("rev-parse", "HEAD^2", cwd=root, check=False).strip() == main_sha else ""))
        return 2
    task = args.task or _task_of(branch)
    if task:                               # task 0853: its one row under Done, with the number
        try:
            merge_train.landed_rows(root, [task], version if version != "no version" else "", titles)
        except ValueError as exc:
            git("checkout", "--", ".", cwd=root, check=False)
            print(f"Not landed:\n{exc}")
            return 2
    after = lists.write_again()
    lost = [] if after or as_merged else [x for x, _ in lists.problems()]
    after += lost + [LOST] * bool(lost)
    after += written_problems(root)         # breaker, task 0584c: never commit a "next" left or a file that breaks
    if after:
        git("checkout", "--", ".", cwd=root, check=False)
        print("Not landed – the numbers were written but would leave this (nothing committed):\n"
              + "\n".join(after))
        return 2
    git("add", "-u", "--", ".", cwd=root)
    if git("diff", "--cached", "--name-only", cwd=root).strip():
        if version == "no version":
            msg = "No version: the counts after merging main (tools/stamps.py --land)"
        else:
            msg = (f"Version {version}: the numbers at merge time (tools/stamps.py --land)\n\n"
                   f"{landed.stamps} stamps, tour sets {', '.join(landed.sets) or 'none'}, CHANGELOG {landed.changelog}"
                   + (f", counts summed in {', '.join(recounted)}" if recounted else ""))
        if args.trailer:
            msg += "\n\n" + "\n".join(args.trailer)
        git("commit", "-q", "-m", msg, cwd=root)
        print(f"Landed {version}: {landed.stamps} stamps, sets {', '.join(landed.sets) or '–'}, CHANGELOG "
              f"{landed.changelog}.")
    else:
        print("Nothing to write: the numbers are in already.")
    if getattr(args, "no_push", False):
        print("Not pushed (--no-push): push once, then wait for the catch-up: python3 tools/ci_status.py --wait")
        return 0
    r = subprocess.run(["git", "push", "-u", "origin", f"HEAD:refs/heads/{branch}"], cwd=root,
                       capture_output=True, text=True)
    print((r.stdout + r.stderr).strip() or "(git push said nothing)")
    if r.returncode:
        print(f"The push failed (exit {r.returncode}): nothing on GitHub changed. Fix what git says, push once.")
        return 5
    print("Pushed. Wait for the catch-up: python3 tools/ci_status.py --wait")
    return 0


# ---------------------------------------------------------------------------------------------- the day it lands

def to_next(root: str, main_ref: str, since_v: str, task: str, cwd: str | None = None) -> dict:
    """For a branch made before 0584c: its own number stamps -> "next", a CHANGELOG section it added (a heading not in
    main's) -> ``changes/<task>.md``, the version files back to where it left main. Returns what changed."""
    cwd = cwd or root
    base_cl = show(main_ref, CHANGELOG, cwd)
    have = set(HEADING_LINE.findall(base_cl))
    text = _read(root, CHANGELOG)
    moved = []
    own = [m for m in re.finditer(r"(?ms)^(## (\d+\.\d+\.\d+) (?:– [^\n]*? )?– (.*?))\n(.*?)(?=^## |\Z)", text)
           if m.group(1) not in have]
    if len(own) > 1:             # checked before anything is written (task 0584c)
        raise ValueError("CHANGELOG.md has more than one section main lacks (" + ", ".join(m.group(2) for m in own)
                         + "): keep only this task's, then run --to-next again")
    if own and os.path.exists(os.path.join(root, CHANGES, f"{task}.md")):
        raise ValueError(f"{CHANGES}/{task}.md is there already: keep it or the CHANGELOG heading, not both")
    mine = [s for s in own_stamps(root, main_ref, since_v, cwd) if s.value != NEXT]
    by_file: dict[str, list] = {}
    for st in mine:
        by_file.setdefault(st.path, []).append((st, NEXT))
    for rel, ch in by_file.items():
        _write(root, rel, set_values(_read(root, rel), ch))
    for m in reversed(own):
        title = re.sub(r"\s*\(tasks? [^)]*\)\s*$", "", m.group(3).strip())
        os.makedirs(os.path.join(root, CHANGES), exist_ok=True)
        _write(root, f"{CHANGES}/{task}.md", f"# {title}\n\n{m.group(4).strip()}\n")
        text = text[:m.start()] + text[m.end():]
        moved.append(m.group(2))
    _write(root, CHANGELOG, text)
    base_v = version_of(show(main_ref, MANIFEST, cwd))
    for rel, rx in VERSION_LINES.items():
        _write(root, rel, rx.sub(lambda m: m.group(1) + base_v + m.group(3), _read(root, rel), count=1))
    return {"stamps": len(mine), "changelog": moved}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--land", action="store_true")
    ap.add_argument("--to-next", action="store_true")
    ap.add_argument("--version", default="")
    ap.add_argument("--task", default="")
    ap.add_argument("--trailer", action="append", default=[])
    ap.add_argument("--as-merged", action="store_true", help="--land: what a merge of main on this branch left out of "
                    "the lists (tools/shared_lists.py) was left out on purpose")
    ap.add_argument("--no-push", action="store_true", help="--land: commit, but do not push")
    a = ap.parse_args(argv)
    if a.land:
        return land(a)
    if a.to_next:
        import ci_status
        branch = git("rev-parse", "--abbrev-ref", "HEAD").strip()
        task = a.task or ci_status.task_of_branch(branch)
        if not task:
            print("Give --task NNNN")
            return 2
        try:
            r = to_next(ROOT, git("merge-base", "HEAD", "origin/main").strip(), fork_version(), task)
        except ValueError as exc:
            print(f"Nothing changed: {exc}")
            return 2
        print(f"{r['stamps']} stamps -> \"next\"; CHANGELOG sections moved to changes/{task}.md: "
              f"{', '.join(r['changelog']) or 'none'}")
        return 0
    left = fragment_problems() + next_problems()
    print("\n".join(left) if left else "no \"next\" stamp and no changes/ file in this tree")
    return 0


if __name__ == "__main__":
    sys.exit(main())
