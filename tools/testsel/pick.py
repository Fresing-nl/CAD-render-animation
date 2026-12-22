"""Task 0788 (prototype): which tests can keep their last green result – from what each test used (rec.py) and the
fingerprints of the files (prints.py).

A test's **key** is a hash over everything it used, taken from ONE state of the repository. The same key = nothing it
used differs = the same result; a store keeps the keys that ran green. How finely a Python file counts (``level``):

- ``file``    the whole file, for every module the test loaded
- ``strict``  the functions that ran; of every loaded module all code outside functions and the list of its functions
- ``refs``    the functions that ran; of the code outside functions what they lead to (``Graph``: a name is followed
              through the imports to its file; a class value counts when used code mentions its name), every statement
              without a name, and what the app's finders look at when it starts
- ``decl``    as ``refs``, but what is only *declared* does not count: a new entry in a list (function list, tour sets,
              PC-check lines, panels, a new module's register call) for a test that never reads that list
- ``own``     as ``decl``, and the code every start of the app runs (``start_code``) counts only where the test's own
              code leads to it: the guard tests, which always run, answer for the start itself
Other files (models, pictures, texts, a source file read as text) always count whole, a listed folder by its names.
"""
import hashlib
import os
import re

APP = "fresing_render/"
LISTS = {"=CLASSES", "=PANELS", "=SETTINGS_SECTIONS", "=PREFS", "=__doc__"}
HANDLER = re.compile(os.environ.get("FR_H") or r"(^|\.)_?(on|before|after)_(?!load)\w+$")   # what Blender calls and nobody names; which
#   ones are switched on at all (register()) and in which order is start_check.py's: its list differs = everything runs
START = APP + "__init__.py"
REGISTER = False                                      # the package's own register(): start_check.py's list of handlers
FAMILY = re.compile(r"fresing_render/(core/functions/(?!__init__)|blender/(tour_sets|steps|lessons)/|pccheck/lines/)")
LINES = APP + "pccheck/lines/"
PROPS = APP + "blender/props"
READERS = {APP + "core/functions/__init__.py": (APP + "core/functions/", {"Function", "_load_families", "fn", "Function.shown_in"}),
           APP + "blender/tour.py": (APP + "blender/tour_sets/", None)}      # None: only these read it:
TOUR_READS = {"find", "apply", "build_all", "open_set"}
ALWAYS = ("tools/requirements-dev.txt", "installer/Install-FresingRender.ps1", "tox.ini", "pytest.ini", ".pytest.ini",
          "setup.cfg", "pyproject.toml", "conftest.py", "tests/__init__.py", "tests/conftest.py")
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
            p = got[1].get(n, "*") if n else ""
            if p:
                ran.add(p)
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
    asked = {norm(f) for f in rec.get("S", ())} | {f[:-3] + "/__init__.py" for f in mods if not f.endswith("__init__.py")}
    return {"asked": asked, "mods": mods, "whole": whole, "dirs": dirs, "seen": seen, "find": find, "git": bool(rec.get("G"))}


def is_fn(p):
    return p != "*" and ":" not in p and p[:1] != "=" and p[-1:] not in "#@"


class Graph:
    """What the pieces of one state mention, followed to the file that has it."""

    ROOTS = ("", "tests/", "tools/", "tools/testsel/", APP)

    def __init__(self, state):
        self.s, self._t, self._cls, self._names = state, {}, {}, None

    def module(self, f, level, name):
        """The file of a dotted module name as ``f`` imports it, or None"""
        if level:
            d = f.split("/")[:-1]
            d = d[:len(d) - (level - 1)] if level > 1 else d
            bases = ["/".join(d) + "/" if d else ""]
        else:
            bases = self.ROOTS
        q = name.replace(".", "/")
        for b in bases:
            for c in ((b + q + ".py", b + q + "/__init__.py") if q else (b + "__init__.py",)):
                if c in self.s.files:
                    return c
        return None

    def alias(self, f, imp):
        """(file, name in it or "") an import stands for, or None (not of this repository)"""
        level, mod, name = imp
        if name:
            g = self.module(f, level, (mod + "." if mod else "") + name)
            if g:
                return g, ""
            g = self.module(f, level, mod)
            return (g, name) if g else None
        g = self.module(f, level, mod)
        return (g, "") if g else None

    def classes(self, f):
        """{class: its value pieces} of a file"""
        if f not in self._cls:
            c = self._cls[f] = {}
            for p in self.s.of(f)[0]:
                if p[-1:] == "#":
                    c.setdefault(p[:-1], [])
            for p in self.s.of(f)[0]:
                if ":" in p:
                    c.setdefault(p.split(":")[0], []).append(p)
        return self._cls[f]

    def names(self):
        """({name: the constants called that}, {name: the class values called that}) in the whole repository"""
        if not self._names:
            consts, values = {}, {}
            for f in self.s.files:
                got = self.s.of(f) if f.endswith(".py") else None
                for p in got[0] if got else ():
                    if p[:1] == "=":
                        if not got[2].get(p, (0, 0, 0, 0, {}))[4]:             # an import line is found by its file only
                            consts.setdefault(p[1:], []).append((f, p))
                    elif ":" in p and not p.split(":")[1].startswith(("bl_", "fr_client", "fr_form")):
                        values.setdefault(p.split(":")[1], []).append((f, p))
            self._names = (consts, values)
        return self._names

    def find(self, f, name, depth=0):
        """The pieces ``name`` means in file ``f`` (followed through its imports)"""
        got = self.s.of(f)
        if got is None or depth > 5:
            return []
        out = []
        if name in got[0]:
            out.append((f, name))
        if "=" + name in got[0]:
            out.append((f, "=" + name))
            imp = got[2].get("=" + name, (0, 0, 0, 0, {}))[4].get(name)
            t = imp and self.alias(f, imp)
            if t and t[1]:
                out += self.find(t[0], t[1], depth + 1)
        return out

    def targets(self, f, p):
        """(pieces a piece leads to, names it uses of things this could not follow, every word it mentions)"""
        k = (f, p)
        if k in self._t:
            return self._t[k]
        got = self.s.of(f)
        r = got[2].get(p) if got else None
        if r is None:
            self._t[k] = ((), frozenset(), frozenset())
            return self._t[k]
        names, attrs, pairs, texts, imp = r
        to, open_ = [], set(texts)

        def means(b):
            """What a name before a dot stands for: a file of ours, "" (something else, not ours) or None (unknown)"""
            i = imp.get(b)
            if i is None and "=" + b in got[0]:
                i = got[2].get("=" + b, (0, 0, 0, 0, {}))[4].get(b)
                if i is None:
                    return None
            if i is None:
                return None
            t = self.alias(f, i)
            return "" if t is None else t[0] if not t[1] else None
        for n in names:
            to += self.find(f, n)
        for a, i in imp.items():
            t = self.alias(f, i)
            if t and t[1]:
                to += self.find(t[0], t[1])
        solved = set()
        for b, a in pairs:
            g = means(b) if b else None
            if g:
                to += self.find(g, a)
            if g is not None:
                solved.add(a)
            else:
                open_.add(a)
        open_ |= attrs - solved - {a for _b, a in pairs}
        self._t[k] = (tuple(set(to)), frozenset(open_), names | attrs | texts)
        return self._t[k]


GUARD = re.compile(r"\b(__version__|manifest_version|FUNCTIONS|ALLOWED|ALLOWED_PREFIXES|LESSONS|SETS|STOPS|read_repo|get_rna_type|bl_rna|dir\(bpy\.(types|ops))\b")


def is_guard(text, cpu, most=120):
    """A test that goes through one of the app's lists always runs at level ``own`` (unless it is long)."""
    return cpu < most and bool(GUARD.search(text))


def start_code(deps, share=0.9, least=600):
    """The functions that run whenever the app starts: those ``share`` of all tests that load their file ran. Not the
    ones in core/ (cheap, tested directly) and not what Blender calls by itself (breaker, round 2: nobody names them)."""
    import collections
    ran, load = collections.Counter(), collections.Counter()
    for d in deps:
        for f, x in d["mods"].items():
            if f.startswith(APP):
                load[f] += 1
                ran.update((f, p) for p in x if is_fn(p))
    return {k for k, n in ran.items() if load[k[0]] >= least and n >= share * load[k[0]]
            and not k[0].startswith(APP + "core/") and not HANDLER.search(k[1])}


def used(dep, g, decl=False, start=frozenset()):
    """-> (pieces the test's result can depend on, {(file, function) named but not run}, every word)"""
    mods = dep["mods"]
    lists = set()
    if decl:                                          # the lists a test reads: it ran a function that goes through them
        for f, (fam, base) in READERS.items():
            ran = mods.get(f, ())
            if TOUR_READS & set(ran) if base is None else any(is_fn(p) and p not in base for p in ran):
                lists.add(fam)
        if any(f.startswith(LINES) for f in mods):    # no start of the app loads the PC check's lines: this test reads them
            lists.add(LINES)
    consts, values = g.names()
    out, there, words, open_ = set(), set(), set(), set()
    todo = []
    mine = set()                                      # files with a function of the test's own, beyond the app's start
    near = set(mods)                                  # the files whose names may be meant by a bare word
    if start:
        near = {f for f, ran in mods.items() if f.startswith(PROPS) or not f.startswith(APP)
                or any(is_fn(p) and (f, p) not in start and not _bare_class(f, p, g) for p in ran)}
    for f, ran in mods.items():
        all_ = not f.startswith(APP)                  # the test's own files: everything in them
        own = any(is_fn(p) and (f, p) not in start and not _bare_class(f, p, g) for p in ran)
        if own and start:
            mine.add(f)
        for p in g.s.of(f)[0]:
            if all_ or (p in ran and is_fn(p) and not _bare_class(f, p, g) and (f, p) not in start):
                if decl and f == START and p in ("register", "unregister") and not REGISTER:
                    continue
                todo.append((f, p))
            elif p[-1:] == "@" and (f in near or any(f.startswith(x) for x in lists)):
                todo.append((f, p))
            elif p == "*" and (own or not start) and not (decl and FAMILY.match(f) and not any(f.startswith(x) for x in lists)):
                todo.append((f, p))
    while todo:
        f, p = todo.pop()
        if (f, p) in out:
            continue
        if is_fn(p) and f.startswith(APP) and f in mods and p not in mods[f] and not _bare_class(f, p, g):
            there.add((f, p))
            continue
        if f not in mods and f.startswith(APP):       # named, never loaded
            there.add((f, p))
            continue
        if decl and (p in LISTS and f.startswith(APP) and f not in mine or p == "=KINDS" and f.startswith(APP + "blender/steps/")
                     or f == START and p in ("register", "unregister") and not REGISTER):
            continue
        out.add((f, p))
        if (f, p) in start:                           # counts (the test's own code calls it), but is not followed on
            continue
        c = p.rsplit(".", 1)[0] if "." in p else p if _bare_class(f, p, g) else ""
        while c and c in g.classes(f):                # a class in use: its bases, its labels, its list of methods
            todo += [(f, q) for q in (c, c + "#") if (f, q) not in out]
            todo += [(f, q) for q in g.classes(f)[c] if q.split(":")[1].startswith(("bl_", "__"))]
            c = c.rsplit(".", 1)[0] if "." in c else ""
        to, op, ws = g.targets(f, p)
        todo += [t for t in to if t not in out and t not in there]
        for w in op - open_:
            todo += [t for t in consts.get(w, ()) if t[0] in near]
        open_ |= op
        for w in ws - words:
            todo += [t for t in values.get(w, ()) if t[0] in near]
        words |= ws
    return out, there, words


def _bare_class(f, p, g):
    return is_fn(p) and p in g.classes(f)


def parts_used(dep, use, state, level):
    """[(file, piece, hash)] a test's key is made of, for one state. ``use`` = used(dep, Graph(the state it ran on))"""
    out = [(f, "whole", state.files.get(f, "-")) for f in ALWAYS]
    for f in sorted(dep["whole"]):
        out.append((f, "whole", state.files.get(f, "-")))
    for w in sorted(use[2]):                          # a file the used code names - Blender may open it without Python
        for f in sorted(state.named.get(w, ())) if "." in w else ():
            if f not in dep["whole"]:
                out.append((f, "named", state.files[f]))
    for f in sorted(dep.get("asked", ())):            # it asked whether this is there (or a folder of that name hides it)
        out.append((f, "is there", "yes" if f in state.files or f in state.dirs else "no"))
    for d in sorted(dep["dirs"]):
        out.append((d + "/", "names", state.listing(d)))
    if level not in ("decl", "own"):                               # a finder's files by the names declared there, its folders by theirs
        for f in sorted(dep["seen"]):
            got = state.of(f) if level != "file" else None
            out.append((f, "declares", h(*sorted(got[0])) if got else state.files.get(f, "-")))
        for d in sorted(dep["find"]):
            out.append((d + "/", "names", state.listing(d)))
    if level == "file":
        return out + [(f, "whole", state.files.get(f, "-")) for f in sorted(dep["mods"])]
    if level == "strict":
        for f in sorted(dep["mods"]):
            got, ran = state.of(f), dep["mods"][f]
            for p, x in (got[0] if got else {"*": "-"}).items():
                if not (p == "=__version__" and f in VERSION_FILES):
                    out.append((f, p, x if not is_fn(p) or p in ran else "there"))
        return out
    for f in sorted(dep["mods"]):                     # the test's own files and helpers: whole, a new test counts too
        if not f.startswith(APP):
            out.append((f, "whole", state.files.get(f, "-")))
    for f, p in sorted(use[0]):
        if not f.startswith(APP):
            continue
        got = state.of(f)
        if not (p == "=__version__" and f in VERSION_FILES):
            out.append((f, p, got[0].get(p, "-") if got else "-"))
    for f, p in sorted(use[1]):
        got = state.of(f)
        out.append((f, p, "there" if got and p in got[0] else "-"))
    return out


def key(dep, use, state, level):
    return h(*(f"{f}|{p}|{x}" for f, p, x in sorted(parts_used(dep, use, state, level))))
