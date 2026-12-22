"""Task 0788 (prototype): what a test really used – recorded while it runs, in every Python process it starts.

Switched on by ``FR_DEPS_OUT`` (a folder) + ``install_pth()``: a one-line ``.pth`` in a Python's site-packages runs this
file at the start of every process of that Python (pytest, its xdist workers, the STEP reader, helper programs, Blender
in the background, the real app – Blender's own Python reads ``.pth`` files too, also with ``-I``).

Two sources, both built into Python:
- ``sys.monitoring`` PY_START, switched off per code object after its first call: which functions ran (a few
  microseconds once per function and test, nothing after it);
- an audit hook: which files of the repository were opened / folders listed, which programs were started.

Every process appends lines to its own file at once (a process that is killed loses nothing):
    T <test>            what follows belongs to this test
    F <file>:<line>     a function that ran (repository path, first line; 0 = the module's own top-level code)
    O <file>            a file opened for reading       L <folder>   a folder listed
    D / E               the same, by one of the app's finders at the start (see _FINDERS)
    S <path>            it asked whether this is there
    X <argument>        a repository path on the command line of a program it started   G   it started git
"""
import os
import sys

OUT = os.environ.get("FR_DEPS_OUT", "")
ROOT = os.environ.get("FR_DEPS_ROOT", "")
TOOL = 4
_fd, _pid, _cur, _seen = None, None, None, set()
_paths: dict = {}
# finders: they read source files at the start only to see what is declared there (which modules register classes, which
# tour sets and asset ids there are) – kept apart (D a file, E a folder), unless a test calls them itself
_FINDERS = ("/blender/registry.py", "/core/tour_files.py", "/core/assets_registry.py", "/tour_sets/__init__.py",
            "/steps/__init__.py", "/lessons/__init__.py", "/pkgutil.py")
# readers that open source files only to find or load modules: covered by the module's own body
_LOADERS = ("<frozen importlib", "/_pytest/", "/importlib/", "/warnings.py", "/traceback.py", "<frozen zipimport")


def _reader(skip=2):
    """'' = a loader (does not count), 'find' = a finder of the app, 'read' = anything else. A loader counts as one only
    when nothing of the repository stands between it and the file (breaker: a test's own read was dropped)."""
    f, ours, kind = sys._getframe(skip), False, "read"
    while f is not None:
        fn = f.f_code.co_filename
        if "/tests/" in fn:
            return "read" if not ours else kind
        if not ours and any(x in fn for x in _LOADERS):
            return ""
        if any(x in fn for x in _FINDERS):
            kind = "find"
        ours = ours or bool(rel(fn))
        f = f.f_back
    return kind


def rel(path):
    """The repository path of a file (the installed extension's files count as the repository's), else ''."""
    got = _paths.get(path)
    if got is None:
        p = path
        got = ""
        if ROOT and p.startswith(ROOT + "/"):
            got = p[len(ROOT) + 1:]
        elif "/user_default/fresing_render/" in p:
            got = "fresing_render/" + p.split("/user_default/fresing_render/", 1)[1]
        elif "/bl_app_templates_user/fresing_render/" in p:
            got = "app_template/fresing_render/" + p.split("/bl_app_templates_user/fresing_render/", 1)[1]
        if got.startswith((".git/", "dist/", "test-results/", "real-app-results/")) or "__pycache__" in got:
            got = ""
        _paths[path] = got
    return got


def put(line):
    global _fd, _pid
    pid = os.getpid()
    if _pid != pid:                                   # the start, or a forked child: a file of its own
        _pid = pid
        _fd = os.open(os.path.join(OUT, f"{pid}-{os.urandom(3).hex()}.txt"), os.O_WRONLY | os.O_CREAT | os.O_APPEND)
        _seen.clear()
        os.write(_fd, f"T {_cur}\n".encode())
    if line not in _seen:
        _seen.add(line)
        os.write(_fd, (line + "\n").encode("utf-8", "replace"))


def _start(code, _off):
    r = rel(code.co_filename)
    if r:
        put(f"F {r}:{0 if code.co_name == '<module>' else code.co_firstlineno}")     # line 0: the module's own body ran
    return sys.monitoring.DISABLE


def _audit(event, args):
    try:
        if event == "open":
            path, mode, flags = args
            if not isinstance(path, (str, bytes)):
                return
            path = os.fsdecode(path)
            if isinstance(flags, int) and flags & (os.O_WRONLY | os.O_CREAT):
                return
            r = rel(path if path.startswith("/") else os.path.abspath(path))
            if not r:
                return
            kind = _reader()
            if not kind:
                return
            put(("D " if kind == "find" else "O ") + r)
        elif event in ("os.listdir", "os.scandir"):
            path = args[0]
            path = os.getcwd() if path is None else path
            if isinstance(path, (str, bytes)):
                path = os.path.abspath(os.fsdecode(path))
                r = "." if path == ROOT else rel(path)
                kind = _reader() if r else ""
                if kind:
                    put(("E " if kind == "find" else "L ") + r)
        elif event in ("subprocess.Popen", "os.posix_spawn", "os.exec"):
            argv = args[1] if len(args) > 1 else ()
            argv = [argv] if isinstance(argv, (str, bytes)) else list(argv or ())
            for a in argv:
                a = os.fsdecode(a) if isinstance(a, (str, bytes, os.PathLike)) else ""
                r = rel(a) if a.startswith("/") else ""
                if not r and ROOT and "/" in a and not a.startswith("/") and os.path.exists(os.path.join(ROOT, a)):
                    r = a
                if r:
                    put("X " + r)
            if argv and os.path.basename(os.fsdecode(argv[0])) == "git":
                put("G")
    except Exception:  # noqa: BLE001 – a recorder never breaks a test
        pass


_stat = os.stat


def _asked(path, *a, **k):
    """os.stat, also behind os.path.exists / isfile / isdir and pathlib: that a test asked whether a path is there"""
    try:
        if isinstance(path, (str, bytes, os.PathLike)):
            q = os.path.normpath(os.path.join(os.getcwd(), os.fsdecode(path)))
            r = rel(q)
            if r and "S " + r not in _seen and _reader():
                put("S " + r)
    except Exception:  # noqa: BLE001
        pass
    return _stat(path, *a, **k)


def mark(test):
    """What runs from now on belongs to ``test`` (also in the programs started from here)."""
    global _cur
    if test == _cur:
        return
    _cur = test
    os.environ["FR_DEPS_TEST"] = test
    _seen.clear()
    if _pid == os.getpid():
        os.write(_fd, f"T {test}\n".encode())
    sys.monitoring.restart_events()


def begin():
    global _cur
    _cur = os.environ.get("FR_DEPS_TEST", "-")
    os.makedirs(OUT, exist_ok=True)
    m = sys.monitoring
    m.use_tool_id(TOOL, "fr_deps")
    m.register_callback(TOOL, m.events.PY_START, _start)
    m.set_events(TOOL, m.events.PY_START)
    sys.addaudithook(_audit)
    for have in (os.supports_dir_fd, os.supports_follow_symlinks, os.supports_fd):
        have.add(_asked)
    os.stat = _asked


def install_pth(site_packages):
    """Put the start line into a Python's site-packages (does nothing in processes without FR_DEPS_OUT)."""
    here = os.path.dirname(os.path.abspath(__file__))
    line = (f"import os, sys; os.environ.get('FR_DEPS_OUT') and 'testsel_rec' not in sys.modules and "
            f"(sys.path.append({here!r}), __import__('rec_start'), sys.path.remove({here!r}))\n")
    p = os.path.join(site_packages, "fr_deps.pth")
    if not os.path.isfile(p) or open(p).read() != line:
        with open(p + f".{os.getpid()}", "w") as fh:
            fh.write(line)
        os.replace(p + f".{os.getpid()}", p)
    return p
