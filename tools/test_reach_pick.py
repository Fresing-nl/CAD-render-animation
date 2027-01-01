"""Task 0877b: which tests can keep their last green result (from study 0788) – what each test used
(``test_reach_rec``) against the fingerprints of the files (``test_reach_pieces``).

A test's record becomes a set of **keys** (what it depends on); each key has a **value** in a state of the repository.
All values the same as when it ran green = nothing it used differs = the same result. A key is (kind, what, piece):

- ``("W", file, "")``     the file, whole (models, pictures, texts, a source file read as text, the test's own files)
- ``("P", file, piece)``  one piece of a source file: a function that ran, a constant or class value it leads to
- ``("E", file, piece)``  that this function is there (named, but it did not run)
- ``("A", path, "")``     whether something of that name is there (the test asked)
- ``("L", folder, "")``   the names in a folder           ``("T", folder, "")``  everything under it
- ``("H", "", "")``     the files that hide a module of Python or of the packages (tests/statistics.py)
- ``("R", NAME, "")``   which files of blender/ have a line NAME = … (found by name: registry.declaring)
- ``("N", name, "")``     every file (not Python) called that: used code names it, Blender may open it without Python

Two **levels** are kept side by side:

- ``own``      0788's recommended one: of the code outside functions only what the test's own code leads to counts (a
               name is followed through the imports to its file; a class value counts when used code mentions its name),
               a new entry in a list does not count for a test that never reads that list, and the code every start of
               the app runs (``start_code``) counts only where the test's own code leads to it
- ``careful``  as ``own``, but every function that ran counts, also the app's start, and so does what lies in a folder
               the test listed
"""
import builtins
import fnmatch
import hashlib
import os
import re
import sys

LEVELS = ("own", "careful")
APP = "fresing_render/"
LISTS = {"=CLASSES", "=PANELS", "=SETTINGS_SECTIONS", "=PREFS", "=__doc__"}
# what Blender calls and nobody names: never start code. Which ones are switched on at all, and in which order, is the
# load check's (test_reach.py start): another list of handlers = nothing is kept
BUILTINS = frozenset(dir(builtins))
MARKS = ("fr_client_view", "fr_form")                  # what lock.py and form_window.py read from every operator class
HIDES = frozenset(sys.stdlib_module_names) | {"numpy", "bpy", "bmesh", "mathutils", "gpu", "blf", "pytest", "_pytest", "pluggy", "xdist", "OCP",
                                              "manifold3d", "pypdfium2", "PIL", "markdown", "playwright", "requests", "addon_utils"}
HIDES |= {"fresing_render", "app_template", "site", "installer"}
HANDLER = re.compile(r"(^|\.)_?(on|before|after)_(?!load)\w+$")
START = APP + "__init__.py"
OWN = {(".", n) for n in ("fresing_render", "app_template", "site", "installer")}
# a test that opens, saves, undoes, renders or plays: what Blender calls then counts, though nobody names it
CALLS = {"load_": {"open_mainfile", "revert_mainfile"}, "save_": {"save_as_mainfile", "save_mainfile"},
         "undo_": {"undo", "redo", "undo_history"}, "redo_": {"undo", "redo", "undo_history"}, "render_": {"render"},
         "frame_change_": {"frame_set", "animation_play"}, "depsgraph_": {""}}                             # "" = always: every update
# lines of blender/ found by name while a function runs; those found at the start (CLASSES, PREFS …) show in the load check
FOUND = {"WEB_PARTS", "WEB_LEFT"}
PREFS = {"=PREFS", "=SCENE_PROPS", "=MAKER_PROPS", "=JOINT_PROPS", "=STEP_PROPS", "=CRANE_PROPS", "=WINCH_PROPS"}
START_ENDS = re.compile(r"(^|\.)_?(un)?register(_\w+)?$|^_?(all_)?classes$|^gather$")
FAMILY = re.compile(r"fresing_render/(core/functions/(?!__init__)|blender/(tour_sets|steps|lessons)/|pccheck/lines/)")
LINES = APP + "pccheck/lines/"
PROPS = APP + "blender/props"
READERS = {APP + "core/functions/__init__.py": (APP + "core/functions/", {"Function", "_load_families", "fn", "Function.shown_in"}),
           APP + "blender/tour.py": (APP + "blender/tour_sets/", None)}      # None: only these read it:
TOUR_READS = {"apply", "build_all", "open_set"}
TOUR = APP + "blender/tour.py"                         # its ``find`` runs at every start (each stop looks whether its name is free):
#                                                        it reads the list only when the test's own code leads to it
# what counts for every test: the packages, Blender, pytest's own settings, and how GitHub runs them
ALWAYS = ("tools/requirements-dev.txt", "installer/Install-FresingRender.ps1", "tox.ini", "pytest.ini", ".pytest.ini",
          "setup.cfg", "pyproject.toml", "conftest.py", "tests/__init__.py", "tests/conftest.py", "tools/ci_shard.py",
          ".github/workflows/tests.yml")
# and for every real-app test: how the app is built, installed and judged (that part runs outside the recorder)
ALWAYS_REAL = ("tools/ci_real_app.py", "tools/ci_check_pccheck.py", "tools/test_install_linux.py", "tools/build_release.py",
               "fresing_render/blender_manifest.toml")
_VER = re.compile(rb'^((?:__version__|version) *= *")[^"]*"', re.M)
VERSION_FILES = ("fresing_render/__init__.py", "fresing_render/blender_manifest.toml")


def h(*xs):
    b = hashlib.blake2b(digest_size=8)
    for x in xs:
        b.update(x if isinstance(x, bytes) else str(x).encode("utf-8", "replace"))
        b.update(b"\0")
    return b.hexdigest()


class State:
    """One state of the repository: ``files`` {path: content id}, ``pieces(path)`` -> test_reach_pieces.pieces(...)"""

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
        self.named = {}                               # file name -> the files (not Python) called that
        for p in files:
            if not p.endswith(".py"):
                self.named.setdefault(p.rpartition("/")[2], []).append(p)
        self._sorted, self._val = sorted(files), {}

    def of(self, path):
        return self._pieces(path) if path in self.files else None

    def value(self, key):
        got = self._val.get(key)
        if got is None:
            got = self._val[key] = self._value(*key)
        return got

    def _value(self, kind, f, piece):
        if kind == "W":
            return self.files.get(f, "-")
        if kind in "PE":
            got = self.of(f)
            x = got[0].get(piece) if got else None
            if got and piece != "*" and not set(piece) & set(".:#@"):         # the same name made another way too: it hides this one
                y = got[0].get(piece[1:] if piece[:1] == "=" else "=" + piece)
                if y:
                    return f"{x or '-'} {y}"
            return "-" if x is None else x if kind == "P" else "there"
        if kind == "H":
            here = {d: {n.partition(".")[0] for n in self.dirs.get(d, ()) if n.endswith(".py") or "." not in n} for d in ("tests", "tools", ".")}
            return h(*sorted(f"{d}/{n}" for d, x in here.items() for n in x
                             if n in HIDES and (d, n) not in OWN or any(n in y for e, y in here.items() if e != d)))
        if kind == "R":
            return h(*sorted(p for p in self.files if p.startswith(APP + "blender/") and p.count("/") == 2 and p.endswith(".py")
                             and "=" + f in self.of(p)[0]))
        if kind == "A":
            return "there" if f in self.files or f in self.dirs else "-"
        if kind == "L" and "*" in f:                  # only the names it looks for
            d, _, n = f.rpartition("/")
            return h(*sorted(fnmatch.filter(self.dirs.get(d, ()), n)))
        if kind == "L":
            return h(*sorted(self.dirs.get(f, ())))
        if kind == "N":
            return h(*(f"{p} {self.files[p]}" for p in sorted(self.named.get(f, ()))))
        if kind == "T":
            import bisect
            if f == ".":
                mine = self._sorted
            else:
                a = bisect.bisect_left(self._sorted, f + "/")
                mine = self._sorted[a:bisect.bisect_left(self._sorted, f + "0")]     # "0" comes right after "/"
            return h(*(f"{p} {self.files[p]}" for p in mine))
        raise ValueError(kind)


# what may stand in a record as a path that was asked about: a name, never a folder of the machine
NAME = re.compile(r"(?!.*\b(home|tmp|Users|runner)/)[\w.@+ -]{1,60}(/[\w.@+ -]{1,60}){0,8}\Z")
ELSEWHERE = re.compile(r"[?\n\"'<>|]|(^|[/:])(home|tmp|Users|private|var)/")


def clean(rec, ref):
    """A test's record as it counts: paths normal and known in ``ref`` (the state it ran on) only.
    -> {"mods": {file: set of pieces that ran}, "whole", "dirs", "trees", "asked": sets, "blind": why it always runs}"""
    norm = os.path.normpath
    mods, whole, dirs, trees = {}, set(), set(), set()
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
    opened = {norm(f) for f in rec["O"]}
    for f in opened | {norm(x) for x in rec["X"] | rec["P"]}:
        if f in ref.files:
            if f in opened or f not in mods:          # a Python program that ran is in mods, function by function
                whole.add(f)
        elif f in ref.dirs and f != "." and f not in opened:
            dirs.add(f)
    for f in {norm(x) for x in rec["P"]}:             # not Python: it can read what lies beside its file
        if f in ref.files and "/" in f and not f.startswith(("tests/test_",)):
            trees.add(f.rpartition("/")[0])
    trees |= {f for f in map(norm, rec["Y"]) if f in ref.dirs}
    whole |= {f for f in map(norm, rec["Y"]) if f in ref.files}
    dirs |= {d for d in map(norm, rec["L"]) if d in ref.dirs or "*" in d}
    asked = set()
    for f in map(norm, rec["S"]):
        if f in ref.files and not f.endswith(".py"):  # it is there and somebody asked: Blender may read it without Python
            whole.add(f)
        elif f.split("/")[0] in ref.dirs and not ELSEWHERE.search(f) or NAME.match(f):
            asked.add(f)                              # not a line of code or an address that somebody asked about
    asked |= {f[:-3] + "/__init__.py" for f in mods if not f.endswith("__init__.py")}
    blind = "it asks git" if rec["G"] else "its record is cut off" if "cut off" in rec["B"] else "it starts a program that is not recorded" if rec["B"] else ""
    return {"asked": asked, "mods": mods, "whole": whole, "dirs": dirs, "trees": trees, "blind": blind}


def is_fn(p):
    return p != "*" and ":" not in p and p[:1] != "=" and p[-1:] not in "#@"


class Graph:
    """What the pieces of one state mention, followed to the file that has it."""

    ROOTS = ("", "tests/", "tools/", APP)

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

    def builtins(self, f, p):
        got = self.s.of(f)
        r = got[2].get(p)
        return [n for n in r[0] & BUILTINS if n not in got[0] and "=" + n not in got[0]] if r else ()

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
                    elif ":" in p and not p.split(":")[1].startswith("bl_"):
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


GUARD = re.compile(r"\b(_all_classes|__subclasses__|registry\.classes|registry\.declaring|__version__|manifest_version|FUNCTIONS|ALLOWED|ALLOWED_PREFIXES|LESSONS|SETS|STOPS|read_repo|get_rna_type|bl_rna|dir\(bpy\.(types|ops))\b")


GUARD_MOST = 300.0                                     # seconds: at level ``own`` a longer one is judged like any other test


def is_guard(text):
    """A test that goes through one of the app's lists: it always runs."""
    return bool(GUARD.search(text))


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


def lists_read(mods):
    """The folders whose entries a test reads as a list: it ran a function that goes through them."""
    lists = set()
    for f, (fam, base) in READERS.items():
        ran = mods.get(f, ())
        if TOUR_READS & set(ran) if base is None else any(is_fn(p) and p not in base for p in ran):
            lists.add(fam)
    if any(f.startswith(LINES) for f in mods):        # no start of the app loads the PC check's lines: this test reads them
        lists.add(LINES)
    return lists


def called(handlers):
    """``handlers`` of the load check -> [(which list, file, function)]"""
    out = []
    for x in handlers or ():
        k, _, f = x.partition(" ")
        if f.startswith("fresing_render."):
            m = re.match(r"(fresing_render(?:\.[a-z_0-9]+)+)\.(.+)\Z", f)
            if m:
                out.append((k, m[1].replace(".", "/") + ".py", m[2].partition(".<")[0]))
    return tuple(out)


def used(dep, g, start=frozenset(), register=False, more=frozenset(), calls=()):
    """-> (pieces the test's result can depend on, {(file, function) named but not run}, every word, the lists it reads). ``start``: the start
    code, which counts only where the test's own code leads to it. ``register``: the package's own register() counts too
    (else the load check answers for it)."""
    mods = dep["mods"]
    lists = lists_read(mods) | more

    def listed(f):
        return any(f.startswith(x) for x in lists)

    def off(f, p):
        return not register and f == START and p in ("register", "unregister")
    consts, values = g.names()
    out, there, words, open_ = set(), set(), set(), set()
    todo = []
    plain, prefs = {}, {}                             # {a start function's last name: …}, {a word in a file's PREFS: …}
    for f, ran in mods.items():
        for p in ran:
            if (f, p) in start and not START_ENDS.search(p):
                plain.setdefault(p.rpartition(".")[2], []).append((f, p))
        if f.startswith(APP + "blender/"):
            for p in PREFS & set(g.s.of(f)[0]):
                for w in g.s.of(f)[2][p][3]:
                    prefs.setdefault(w, []).append((f, p))
    mine = set()                                      # files with a function of the test's own, beyond the app's start
    near = set(mods)                                  # the files whose names may be meant by a bare word
    for f, ran in mods.items():
        if any(is_fn(p) and (f, p) not in start and not _bare_class(f, p, g) for p in ran):
            if start:
                mine.add(f)
        elif start and f.startswith(APP) and not f.startswith(PROPS):
            if not f.startswith(APP + "core/"):
                near.discard(f)
    for f, ran in mods.items():
        ours = f.startswith(APP)
        for p in {**g.s.of(f)[0], "*": 0}:                # "*" also when there is none: a line that comes
            if not ours or (p in ran and is_fn(p) and not _bare_class(f, p, g) and (f, p) not in start):
                if not off(f, p):                     # the test's own files: everything in them
                    todo.append((f, p))
            elif p[-1:] == "@" and (f in near or listed(f)):
                todo.append((f, p))
            elif p == "*" and (f in mine or not start or f.startswith(APP + "core/")) and (listed(f) or not FAMILY.match(f)):
                todo.append((f, p))
    calls_of: dict = {}
    for k, f, p in calls:
        for w in next((x for a, x in CALLS.items() if k.startswith(a)), ()):
            calls_of.setdefault(w, []).append((f, p))
    todo += [t for t in calls_of.get("", ()) if t[0] in mods and t[1] in mods[t[0]]]
    while todo:
        f, p = todo.pop()
        if (f, p) in out:
            continue
        ours = f.startswith(APP)
        if is_fn(p) and ours and f in mods and p not in mods[f] and not _bare_class(f, p, g):
            there.add((f, p))
            continue
        if f not in mods and ours:                    # named, never loaded
            there.add((f, p))
            continue
        if off(f, p) or ours and (p in LISTS and f not in mine and not f.startswith((APP + "core/", APP + "lifting_model/")) or p == "=KINDS" and f.startswith(APP + "blender/steps/")):
            continue                                  # only declared there: the test never reads that list
        out.add((f, p))
        if (f, p) in start and START_ENDS.search(p):  # the app's own switching on: the load check's
            continue
        if ours:                                      # a builtin it uses: a new function of that name would hide it
            there.update((f, n) for n in g.builtins(f, p))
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
        if not ours:                                  # a start function the test names itself (its module came out of a fixture)
            todo += [t for w in ws - words for t in plain.get(w, ())]
        for w in ws - words:
            out.update(t for t in prefs.get(w, ()))   # a setting it reads by name: its default
            todo += [t for t in calls_of.get(w, ()) if t[0] in mods and t[1] in mods[t[0]]]
        for w in ws - words:
            todo += [t for t in values.get(w, ()) if t[0] in near or w in MARKS and t[0] in mods]
        words |= ws
    tours = READERS[TOUR][0]
    if (TOUR, "find") in out and tours not in lists:
        return used(dep, g, start, register, frozenset({tours}), calls)
    return out, there, words, lists


def _bare_class(f, p, g):
    return is_fn(p) and p in g.classes(f)


def keys(dep, g, level, start, real=False, calls=()):
    """Everything the test's result can depend on, as keys (see the top), worked out on the state it ran on."""
    got, there, words, lists = used(dep, g, start if level == "own" else frozenset(), register=level == "careful", calls=calls)
    out = {("H", "", "")} | {("W", f, "") for f in ALWAYS + (ALWAYS_REAL if real else ())}
    out |= {("W", f, "") for f in dep["whole"]}
    out |= {("W", f, "") for f in dep["mods"] if not f.startswith(APP)}      # the test's own files and helpers: whole
    out |= {("N", w, "") for w in words if "." in w and not w.endswith(".py")}
    if (APP + "blender/registry.py", "declaring") in got:
        out |= {("R", w, "") for w in FOUND & words}
    out |= {("A", f, "") for f in dep["asked"]}
    out |= {("L", d, "") for d in dep["dirs"] | {x.rstrip("/") for x in lists}}     # a new file there too
    out |= {("T", d, "") for d in dep["trees"]}
    if level == "careful":
        out |= {("W", d + "/" + n, "") for d in dep["dirs"] if d != "." for n in g.s.dirs.get(d, ())
                if d + "/" + n in g.s.files and not n.endswith(".py")}
        out |= {("P", f, p) for f, ran in dep["mods"].items() if f.startswith(APP) for p in ran if p in g.s.of(f)[0]}
    out |= {("P", f, p) for f, p in got if f.startswith(APP)}
    out |= {("E", f, p) for f, p in there}
    return {k for k in out if not (k[0] in "PE" and k[2] == "=__version__" and k[1] in VERSION_FILES)}
