"""Task 0877b: what a test really used – recorded while it runs, in every Python process it starts (from study 0788).

Switched on by ``FR_REACH_OUT`` (a folder) + ``install_pth()``: a one-line ``.pth`` in a Python's site-packages starts
this file in every process of that Python (pytest, the STEP reader, helper programs, Blender in the background, the
real app – Blender's own Python reads ``.pth`` files too, also with ``-I``). Without ``FR_REACH_OUT`` it does nothing.

Two sources, both built into Python: ``sys.monitoring`` PY_START, switched off per code object after its first call
(which functions ran), and an audit hook (files opened, folders listed, programs started); ``os.stat`` is wrapped for
"is this there?". Only paths of the repository are written down, relative to it: no path of the machine, no contents.

Every process appends lines to its own file at once (a process that is killed loses nothing):
    T <test>            what follows belongs to this test
    F <file>:<line>     a function that ran (0 = the module's own top-level code)
    O <file>            a file opened for reading       L <folder>[/<pattern>]   a folder listed
    D / E               the same, by one of the app's finders at the start (see _FINDERS)
    S <path>            it asked whether this is there
    X <path>            a path of the repository on the command line of a Python program it started
    P <path>            the same for any other program (it may read what lies beside that file)
    Y <path>            linked to: whatever is under it may be read by another name
    G                   it started git                  B <program>  it started a program that is not recorded
"""
import os
import sys

OUT = os.environ.get("FR_REACH_OUT", "")
ROOT = os.environ.get("FR_REACH_ROOT", "")
TOOL = 4
_fd, _pid, _cur, _seen = None, None, None, set()
_file, _late = "", []                                 # this process' file; what could not be written yet
LOST = ".lost"                                        # beside the file, while it lacks something
_paths: dict = {}
# finders: they read source files at the start only to see what is declared there (which modules register classes, which
# tour sets and asset ids there are) – kept apart (D a file, E a folder), unless a test calls them itself
_FINDERS = ("/blender/registry.py", "/core/tour_files.py", "/core/assets_registry.py", "/tour_sets/__init__.py",
            "/steps/__init__.py", "/lessons/__init__.py")
# a finder that looks for files of certain names only: the folder counts by those names (L <folder>/<pattern>), the files
# it opens as a finder's {file: (function, patterns)}
_BY_NAME = {"/blender/drive.py": ("_load_kinds", ("drive_*.py", "vehicle_*.py"))}
# readers that open source files only to find or load modules: covered by the module's own body
_LOADERS = ("<frozen importlib", "/_pytest/", "/importlib/", "/warnings.py", "/traceback.py", "/linecache.py",
            "<frozen zipimport")
_SHELLS = ("sh", "bash", "xvfb-run", "env", "nice", "timeout", "setsid")     # they hand the environment on


def _reader(skip=2):
    """'' = a loader (does not count), 'find' = a finder of the app (or the names it looks for), 'read' = anything else.
    A loader counts as one only when nothing of the repository stands between it and the file (0788's breaker: a test's own
    read was dropped) – and not when the repository's code reads its own text (``inspect.getsource``)."""
    f, ours, kind, loader, text = sys._getframe(skip), False, "read", False, False
    while f is not None:
        fn = f.f_code.co_filename
        if not ours:
            if rel(fn):
                if loader and not text:
                    return ""
                ours = True
            else:
                loader = loader or any(x in fn for x in _LOADERS)
                text = fn.endswith("/inspect.py") or text and "/_pytest/" not in fn
        if "/tests/" in fn:
            return kind
        if any(x in fn for x in _FINDERS):
            kind = "find"
        elif kind == "read" and fn.endswith(tuple(_BY_NAME)):
            fun, names = _BY_NAME[next(x for x in _BY_NAME if fn.endswith(x))]
            if f.f_code.co_name == fun:
                kind = names
        f = f.f_back
    return kind if ours or not loader else ""


def rel(path):
    """The repository path of a file (the installed extension's files count as the repository's), else ''."""
    got = _paths.get(path)
    if got is None:
        got = ""
        if ROOT and path.startswith(ROOT + "/"):
            got = path[len(ROOT) + 1:]
        elif "/user_default/fresing_render/" in path:
            got = "fresing_render/" + path.split("/user_default/fresing_render/", 1)[1]
        elif "/bl_app_templates_user/fresing_render/" in path:
            got = "app_template/fresing_render/" + path.split("/bl_app_templates_user/fresing_render/", 1)[1]
        if got.startswith((".git/", "dist/", "test-results/", "real-app-results/")) or "__pycache__" in got:
            got = ""
        _paths[path] = got
    return got


def _write(data):
    """Never raises: a test may fill the disk on purpose (a limit on every file's size). What cannot be written waits;
    a mark beside the file says so until it is written – a process that ends with it has no whole record."""
    try:
        if _late:
            _late.append(data)
            while _late:
                n = os.write(_fd, _late[0])
                if n < len(_late[0]):
                    _late[0] = _late[0][n:]
                else:
                    del _late[0]
            os.unlink(_file + LOST)
        else:
            n = os.write(_fd, data)
            if n < len(data):
                _late.append(data[n:])
                os.close(os.open(_file + LOST, os.O_WRONLY | os.O_CREAT))
    except Exception:  # noqa: BLE001
        try:
            if not _late:
                _late.append(data)
            os.close(os.open(_file + LOST, os.O_WRONLY | os.O_CREAT))        # an empty file always fits
        except Exception:  # noqa: BLE001
            pass


def put(line):
    global _fd, _pid, _file
    pid = os.getpid()
    if _pid != pid:                                   # the start, or a forked child: a file of its own
        _pid = pid
        _file = os.path.join(OUT, f"{pid}-{os.urandom(3).hex()}.txt")
        _fd = os.open(_file, os.O_WRONLY | os.O_CREAT | os.O_APPEND)
        _seen.clear()
        _late.clear()
        _write(f"T {_cur}\n".encode())
    if line not in _seen:
        _seen.add(line)
        _write((line.replace("\n", "?") + "\n").encode("utf-8", "replace"))


def _start(code, _off):
    try:
        r = rel(code.co_filename)
        if r:
            put(f"F {r}:{0 if code.co_name == '<module>' else code.co_firstlineno}")     # line 0: the module's own body ran
    except Exception:  # noqa: BLE001 – a recorder never breaks a test
        pass
    return sys.monitoring.DISABLE


def _program(argv, env):
    """A program was started: the repository's files on its command line, and whether it is recorded too."""
    argv = [argv] if isinstance(argv, (str, bytes, os.PathLike)) else list(argv or ())
    argv = [os.fsdecode(a) if isinstance(a, (str, bytes, os.PathLike)) else "" for a in argv]
    if len(argv) == 1 and " " in argv[0]:             # shell=True: one line of text
        argv = argv[0].split()
    name = os.path.basename(argv[0]) if argv else ""
    if name == "git" or "git" in argv[1:4]:
        put("G")
    ours = "python" in name or "blender" in name.lower()
    shell = name in _SHELLS
    here = False
    for a in argv:
        a = a.strip("'\"")
        if shell and ("python" in os.path.basename(a) or os.path.basename(a).lower() == "blender"):
            ours = True
        r = "" if not a.startswith("/") else "." if a == ROOT else rel(os.path.normpath(a))
        if not r and ROOT and a and not a.startswith(("/", "-")) and os.path.exists(os.path.join(ROOT, a)):
            r = os.path.normpath(a)
        if r:
            here = True
            put(("X " if ours else "P ") + r)
    gone = env is not None and not (env.get("FR_REACH_OUT") or env.get(b"FR_REACH_OUT")) if hasattr(env, "get") else \
        env is not None and not any(os.fsencode(x).startswith(b"FR_REACH_OUT=") for x in env)
    if (ours or here) and (gone or ours and "-S" in argv[1:]):
        put("B " + name)


def _audit(event, args):
    try:
        if event == "open":
            path, mode, flags = args
            if not isinstance(path, (str, bytes)):
                return
            path = os.fsdecode(path)
            if isinstance(flags, int) and flags & (os.O_WRONLY | os.O_CREAT):
                return
            r = rel(path if path.startswith("/") and "/.." not in path else os.path.abspath(path))
            if r:
                kind = _reader()
                if kind:
                    put(("O " if kind == "read" else "D ") + r)
        elif event in ("os.listdir", "os.scandir"):
            path = args[0]
            path = os.getcwd() if path is None else path
            if isinstance(path, (str, bytes)):
                path = os.path.abspath(os.fsdecode(path))
                r = "." if path == ROOT else rel(path)
                kind = _reader() if r else ""
                if isinstance(kind, tuple):
                    for n in kind:
                        put(f"L {r}/{n}")
                elif kind:
                    put(("E " if kind == "find" else "L ") + r)
        elif event == "subprocess.Popen":
            _program(args[1], args[3])
        elif event in ("os.posix_spawn", "os.exec"):
            _program(args[1], args[2])
        elif event == "os.system":
            _program(args[0], None)
        elif event in ("os.symlink", "os.link"):
            p = os.path.abspath(os.fsdecode(args[0]))
            r = "." if p == ROOT else rel(p)
            if r:
                put("Y " + r)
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


def begin():
    """Start recording in this process (from the .pth line). Never raises."""
    global _cur
    try:
        _cur = os.environ.get("FR_REACH_TEST", "-")
        os.makedirs(OUT, exist_ok=True)
        m = sys.monitoring
        m.use_tool_id(TOOL, "fr_reach")
        m.register_callback(TOOL, m.events.PY_START, _start)
        m.set_events(TOOL, m.events.PY_START)
        sys.addaudithook(_audit)
        for have in (os.supports_dir_fd, os.supports_follow_symlinks, os.supports_fd):
            have.add(_asked)
        os.stat = _asked
        import atexit
        atexit.register(lambda: _late and _write(b""))
        put("T " + _cur)                              # a process that did nothing of ours is in the record too
    except Exception as e:  # noqa: BLE001
        sys.stderr.write(f"test_reach: not recording ({type(e).__name__})\n")


PTH = "fr_reach_%d.pth"                               # one per recording: two at a time, or one inside another, are fine


def install_pth(site_packages):
    """Put the start line into a Python's site-packages (does nothing in processes without FR_REACH_OUT). Take it out
    again with ``remove_pth``: these folders are kept in GitHub's cache."""
    here = os.path.dirname(os.path.abspath(__file__))
    line = (f"import os, sys; os.environ.get('FR_REACH_OUT') and 'test_reach_rec' not in sys.modules and "
            f"(sys.path.append({here!r}), __import__('test_reach_rec').begin(), sys.path.remove({here!r}))\n")
    for n in os.listdir(site_packages):               # left by a recording that was stopped
        pid = n[len("fr_reach_"):-len(".pth")] if n.startswith("fr_reach_") and n.endswith(".pth") else ""
        if pid.isdigit() and not os.path.exists(f"/proc/{pid}") and os.path.isdir("/proc"):
            _gone(os.path.join(site_packages, n))
    p = os.path.join(site_packages, PTH % os.getpid())
    with open(p + ".new", "w", encoding="utf-8") as fh:
        fh.write(line)
    os.replace(p + ".new", p)
    return p


def _gone(path):
    try:
        os.remove(path)
    except OSError:
        pass


def remove_pth(site_packages):
    _gone(os.path.join(site_packages, PTH % os.getpid()))
