"""Task 0788 (prototype): which tests can keep their last green result – from what each test used (rec.py) and the
fingerprints of the files (prints.py).

A test's **key** is a hash over everything it used, taken from ONE state of the repository. The same key = nothing it
used differs = the same result; a store keeps the keys that ran green. How finely a Python file counts (``level``):

- ``file``    the whole file, for every module the test loaded
- ``strict``  the functions that ran; of every loaded module all code outside functions and the list of its functions
- ``names``   the functions that ran; of the code outside functions only what those functions (or other used code)
              mention by name, plus every statement without a name (calls, if / try blocks)
- ``lists``   as ``names``, but what is only declared does not count: the registration lists (CLASSES, PANELS …) and
              what the app's finders look at when it starts
Other files (models, pictures, texts, a source file read as text) always count whole, a listed folder by its names.
"""
import hashlib
import os
import re

LISTS = {"=CLASSES", "=PANELS", "=SETTINGS_SECTIONS", "=PREFS", "=KINDS"}
ALWAYS = ("tools/requirements-dev.txt", "installer/Install-FresingRender.ps1", "tox.ini", "pytest.ini", "setup.cfg")
_VER = re.compile(rb'^((?:__version__|version) *= *")[^"]*"', re.M)
VERSION_FILES = ("fresing_render/__init__.py", "fresing_render/blender_manifest.toml")


def h(*xs):
    b = hashlib.blake2b(digest_size=12)
    for x in xs:
        b.update(x if isinstance(x, bytes) else str(x).encode("utf-8", "replace"))
        b.update(b"\0")
    return b.hexdigest()


class State:
    """One state of the repository: ``files`` {path: content id}, ``pieces(content id)`` -> prints.pieces(...)"""

    def __init__(self, files, pieces):
        self.files, self._pieces = files, pieces
        self.dirs = {}
        for p in files:
            while True:
                d, _, n = p.rpartition("/")
                s = self.dirs.setdefault(d or ".", set())
                if n in s:
                    break
                s.add(n)
                if not d:
                    break
                p = d
        self._listing = {}
        self.named = {}                               # file name -> the files (not Python) called that
        for p in files:
            if not p.endswith(".py"):
                self.named.setdefault(p.rpartition("/")[2], []).append(p)

    def of(self, path):
        c = self.files.get(path)
        return self._pieces(c) if c else None

    def listing(self, d):
        if d not in self._listing:
            self._listing[d] = h(*sorted(self.dirs.get(d, ())))
        return self._listing[d]


def clean(rec, ref):
    """A test's record as it counts: paths normal and tracked in ``ref`` only.
    -> {"mods": {file: set of pieces that ran}, "whole": set, "dirs": set, "seen": set, "find": set, "git": bool}
    (seen / find: the files read and folders listed by the app's finders at the start)"""
    norm = os.path.normpath
    mods, whole, dirs = {}, set(), set()
    for f, lines in rec["F"].items():
        f = norm(f)
        got = ref.of(f) if f.endswith(".py") else None
        if got is None:
            continue
        ran = mods.setdefault(f, set())
        for n in lines:
            if n:
                ran.add(got[1].get(n, "*"))
    for f in list(rec["O"]) + list(rec["X"]):
        f = norm(f)
        if f in ref.files and not (f in mods and f in {norm(x) for x in rec["X"]} and f not in rec["O"]):
            whole.add(f)
        elif f in rec["X"] and f in ref.dirs:
            dirs.add(f)
    for d in rec["L"]:
        d = norm(d)
        if d in ref.dirs:
            dirs.add(d)
    seen = {norm(f) for f in rec.get("D", ())} & set(ref.files) - whole
    find = {norm(d) for d in rec.get("E", ())} & set(ref.dirs) - dirs
    return {"mods": mods, "whole": whole, "dirs": dirs, "seen": seen, "find": find, "git": bool(rec.get("G"))}


def words_of(dep, ref):
    """Every name the used code mentions: the functions that ran, then the top-level code they lead to."""
    got = {f: ref.of(f) for f in dep["mods"]}
    seen, todo = set(), []
    index = {}
    for f, (parts, _l, words) in ((f, g) for f, g in got.items() if g):
        for p in parts:
            if p.startswith("="):
                index.setdefault(p[1:], []).append((f, p))
            elif p != "*" and "." not in p and p not in dep["mods"][f]:
                index.setdefault(p, []).append((f, p))       # a class: its own body counts once it is named
        todo.append(words.get("*", set()))
        for p in dep["mods"][f]:
            todo.append(words.get(p, set()))
            if "." in p:
                todo.append(words.get(p.rsplit(".", 1)[0], set()) | {p.split(".")[0]})
    while todo:
        for w in todo.pop():
            if w in seen:
                continue
            seen.add(w)
            for f, p in index.get(w, ()):
                todo.append(got[f][2].get(p, set()))
    return seen


def parts_used(dep, words, state, level):
    """[(file, piece, hash)] a test's key is made of, for one state."""
    out = [(f, "whole", state.files.get(f, "-")) for f in ALWAYS]
    for f in sorted(dep["whole"]):
        out.append((f, "whole", state.files.get(f, "-")))
    for w in sorted(words):                           # a file the used code names – Blender may open it without Python
        for f in sorted(state.named.get(w, ())) if "." in w else ():
            if f not in dep["whole"]:
                out.append((f, "named", state.files[f]))
    for d in sorted(dep["dirs"]):
        out.append((d + "/", "names", state.listing(d)))
    if level != "lists":                              # a finder's files by the names declared there, its folders by theirs
        for f in sorted(dep["seen"]):
            got = state.of(f) if level != "file" else None
            out.append((f, "declares", h(*sorted(got[0])) if got else state.files.get(f, "-")))
        for d in sorted(dep["find"]):
            out.append((d + "/", "names", state.listing(d)))
    for f in sorted(dep["mods"]):
        if level == "file":
            out.append((f, "whole", state.files.get(f, "-")))
            continue
        got = state.of(f)
        if got is None:
            out.append((f, "whole", "-"))
            continue
        parts, ran = got[0], dep["mods"][f]
        for p in ran:
            if p != "*" and p not in parts:
                out.append((f, p, "-"))
        classes = {p for p in parts if not p.startswith("=") and p != "*" and p + "." in _prefixes(parts)}
        for p, x in parts.items():
            if p in ran:
                out.append((f, p, x))
            elif p == "=__version__" and f in VERSION_FILES:
                continue
            elif p == "*":
                out.append((f, p, x))
            elif p.startswith("=") or p in classes or _is_class(p, got):
                if level == "strict" or p[1:] in words or p.split(".")[0] in words:
                    if not (level == "lists" and p in LISTS):
                        out.append((f, p, x))
            elif level == "strict" or p.rsplit(".", 1)[-1] in words:      # a function that did not run: that it is there
                out.append((f, p, "there"))
    return out


_PRE = {}


def _prefixes(parts):
    k = id(parts)
    if k not in _PRE:
        _PRE[k] = (parts, {p.rsplit(".", 1)[0] + "." for p in parts if "." in p and not p.startswith("=")})
    return _PRE[k][1]


def _is_class(p, got):
    return p[:1].isupper() and p not in ("*",)


def key(dep, words, state, level):
    return h(*(f"{f}|{p}|{x}" for f, p, x in sorted(parts_used(dep, words, state, level))))
