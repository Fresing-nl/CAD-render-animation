"""The user guide's source: ``docs/guide/`` – one file per chapter, 4 Motion and 5 Scene & Render one file per section
(task 0537b, the owner's pick 4 of study 0537). No Blender.

Layout (the order is the order of the names; numbers in steps of 10 leave room for a new chapter or section)::

    docs/guide/README.md                     the notes for the chats (was the comment at the top of USER-GUIDE.md)
    docs/guide/000-head.md                   the guide's title and its first lines
    docs/guide/010-layout.md                 a chapter: its anchor line, its ## heading, its text
    docs/guide/090-motion/000-motion.md      4 Motion's own lines up to its first ### section
    docs/guide/090-motion/010-<anchor>.md    one ### section of 4 Motion (with its #### sub-sections)

A piece is named after the anchor (``<a id="…">``) above its heading – anchors never change, so the names do not
either. ``text(root)`` joins the pieces into exactly the text ``docs/USER-GUIDE.md`` had; ``split(text)`` cuts such a
text into the pieces again (the split of task 0537b and ``tools/guide_carry.py`` use it).
"""

from __future__ import annotations

import os
import re

GUIDE_DIR = os.path.join("docs", "guide")
README = "README.md"
NOTES_KEY = "_notes"            # the piece that is README.md
HEAD_KEY = "_head"              # the piece before the first chapter
FOLDERS = ("motion", "scene", "animation")    # chapters kept as a folder of one file per section (4 Motion, 5 Scene & Render, 6 Animation – task 0721)
STEP = 10

PREFACE = """# Notes for the chats that edit the user guide

The guide's source is this folder (task 0537b): one file per chapter, **4 Motion**, **5 Scene & Render** and **6 Animation** one file
per section, in the order of their names. `tools/build_guide.py` joins them into one page; pictures are named
`img/…` as seen from `docs/` (so a file's pictures do not show in GitHub's preview of it). A new chapter or section is a
new file whose number lies between its neighbours', named after its anchor. A branch that still edits the old
`docs/USER-GUIDE.md` runs `python3 tools/guide_carry.py` after merging `main`.

The notes below were the comment at the top of `docs/USER-GUIDE.md`; edit them here, between the two fence lines.

"""
FENCE = "```text\n"
FENCE_END = "```\n"

_ANCHOR = re.compile(r'<a id="([^"]+)"></a>\n\Z')


def root_dir(root: str) -> str:
    return os.path.join(root, GUIDE_DIR)


# --------------------------------------------------------------------------------------------- cutting into pieces

def _cuts(lines: list, start: int, end: int, prefix: str) -> list:
    """Indices in lines[start:end] where a piece starts: a heading line with ``prefix`` (its anchor line above it goes
    with it)."""
    out = []
    for i in range(start, end):
        if lines[i].startswith(prefix):
            out.append(i - 1 if i > start and _ANCHOR.match(lines[i - 1]) else i)
    return out


def _key(piece_lines: list) -> str:
    m = _ANCHOR.match(piece_lines[0]) if piece_lines else None
    return m.group(1) if m else ""


def split(text: str) -> list:
    """The pieces of a whole guide text, in order: ``[(key, folder_key or None, text)]``. ``key`` is the anchor of the
    piece's heading (``_notes`` = the comment at the top, ``_head`` = the lines before the first chapter);
    ``folder_key`` is the chapter whose folder holds it (the folder's first piece has key == folder_key).
    ``"".join`` of the texts (the notes wrapped back in their comment) is ``text``."""
    lines = text.splitlines(keepends=True)
    out = []
    i = 0
    if lines and lines[0] == "<!--\n":
        j = next((k for k in range(1, len(lines)) if lines[k] == "-->\n"), None)
        if j is not None:
            out.append((NOTES_KEY, None, "".join(lines[1:j])))
            i = j + 1
    chapters = _cuts(lines, i, len(lines), "## ")
    bounds = chapters + [len(lines)]
    if not chapters or chapters[0] > i:
        out.append((HEAD_KEY, None, "".join(lines[i:bounds[0] if chapters else len(lines)])))
    for a, b in zip(chapters, bounds[1:]):
        key = _key(lines[a:b]) or f"chapter-{a}"
        if key in FOLDERS:
            sec = _cuts(lines, a + 2, b, "### ")
            sb = [a] + sec + [b]
            out.append((key, key, "".join(lines[sb[0]:sb[1]])))
            for c, d in zip(sb[1:-1], sb[2:]):
                out.append((_key(lines[c:d]) or f"section-{c}", key, "".join(lines[c:d])))
        else:
            out.append((key, None, "".join(lines[a:b])))
    return out


def readme_text(notes: str) -> str:
    return PREFACE + FENCE + notes + FENCE_END


def notes_of(readme: str) -> str:
    """The notes inside README.md (between its fence lines)."""
    a = readme.index(FENCE) + len(FENCE)
    b = readme.rindex(FENCE_END)
    return readme[a:b]


def layout(pieces: list) -> dict:
    """{key: path relative to docs/guide/} for the pieces of ``split``, numbered in steps of 10."""
    out, n, sub = {}, 0, {}
    for key, folder, _t in pieces:
        if key == NOTES_KEY:
            out[key] = README
        elif folder is None:
            out[key] = f"{n:03d}-{'head' if key == HEAD_KEY else key}.md"
            n += STEP
        elif key == folder:
            sub[folder] = 0
            out[key] = f"{n:03d}-{folder}/000-{folder}.md"
            out["/" + folder] = f"{n:03d}-{folder}"
            n += STEP
        else:
            sub[folder] += STEP
            out[key] = f"{out['/' + folder]}/{sub[folder]:03d}-{key}.md"
    return {k: v for k, v in out.items() if not k.startswith("/")}


def write(root: str, text: str) -> list:
    """Cut ``text`` into ``docs/guide/`` (the split of task 0537b). Returns the paths written."""
    pieces = split(text)
    paths = layout(pieces)
    base = root_dir(root)
    out = []
    for key, _f, body in pieces:
        path = os.path.join(base, paths[key])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(readme_text(body) if key == NOTES_KEY else body)
        out.append(path)
    return out


# --------------------------------------------------------------------------------------------- reading the pieces

def files(root: str) -> list:
    """The guide's files in their order (README.md, holding the notes, first): absolute paths."""
    base = root_dir(root)
    out = []
    readme = os.path.join(base, README)
    if os.path.isfile(readme):
        out.append(readme)

    def walk(folder):
        for name in sorted(os.listdir(folder)):
            path = os.path.join(folder, name)
            if name == README or name.startswith("."):
                continue
            if os.path.isdir(path):
                walk(path)
            elif name.endswith(".md"):
                out.append(path)
    if os.path.isdir(base):
        walk(base)
    return out


def _read(path: str) -> str:
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


def piece_text(path: str) -> str:
    """A file's share of the joined text (README.md: its notes wrapped in the comment)."""
    t = _read(path)
    return "<!--\n" + notes_of(t) + "-->\n" if os.path.basename(path) == README else t


def text(root: str) -> str:
    """The whole guide as one text (the same as ``docs/USER-GUIDE.md`` before task 0537b)."""
    return "".join(piece_text(p) for p in files(root))


def line_map(root: str) -> list:
    """For every line of ``text(root)``: (file, line in that file counted from 1) – for git blame."""
    out = []
    for p in files(root):
        n = piece_text(p).count("\n")
        if os.path.basename(p) == README:
            first = _read(p)[:_read(p).index(FENCE) + len(FENCE)].count("\n")   # the fence line's number
            out.append((p, first))                                                 # "<!--" -> the opening fence
            out.extend((p, first + k) for k in range(1, n - 1))
            out.append((p, first + n - 1))                                         # "-->" -> the closing fence
        else:
            out.extend((p, k) for k in range(1, n + 1))
    return out


def keys_of(root: str) -> dict:
    """{key: absolute path} of the files in docs/guide/ (the key read from the file's first line)."""
    out = {}
    for p in files(root):
        if os.path.basename(p) == README:
            out[NOTES_KEY] = p
            continue
        first = _read(p).splitlines(keepends=True)[:1]
        out[_key(first) or HEAD_KEY] = p
    return out
