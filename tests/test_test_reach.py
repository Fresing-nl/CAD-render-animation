"""Task 0877b: tools/test_reach.py – what a test used is recorded whole, a change to any of it makes the test run, and the
trial never changes what GitHub tests. The app here is a tiny made-up one: recorded once, then changed in many ways."""

import json
import lzma
import os
import re
import subprocess
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import test_reach as tr  # noqa: E402
import test_reach_pick as pick  # noqa: E402
import test_reach_start as start  # noqa: E402

APP = {
    "fresing_render/__init__.py": '__version__ = "0.2.1"\n',
    "fresing_render/core/__init__.py": "",
    "fresing_render/core/units.py": "CM = 0.01\nINCH = 0.0254\nNOT_USED = 3\n\n\ndef metres(x):\n    return x * CM\n\n\n"
                                    "def feet(x):\n    return x * 12 * INCH\n",
    "fresing_render/core/box.py": "import os\n\nfrom . import units\n\nHERE = os.path.dirname(__file__)\n\n\nclass Box:\n    lid = 2\n    colour = 'red'\n\n"
                                  "    def __init__(self, a):\n        self.a = units.metres(a)\n\n    def volume(self):\n        return self.a ** 3 * self.lid\n\n"
                                  "    def paint(self):\n        return self.colour\n\n\ndef sizes():\n    with open(os.path.join(HERE, '..', 'data', 'sizes.txt')) as fh:\n"
                                  "        return [int(x) for x in fh]\n\n\ndef extra():\n    return os.path.exists(os.path.join(HERE, '..', 'data', 'extra.txt'))\n\n\n"
                                  "def models():\n    return sorted(os.listdir(os.path.join(HERE, '..', 'data', 'models')))\n",
    "fresing_render/core/other.py": "def nobody():\n    return 1\n",
    "fresing_render/core/worker.py": "from fresing_render.core import units\n\nif __name__ == '__main__':\n    print(units.feet(2))\n",
    "fresing_render/blender/__init__.py": "",
    "fresing_render/blender/drive.py": "import os\n\n\ndef _load_kinds():\n    d = os.path.join(os.path.dirname(__file__), '..', 'core')\n"
                                       "    return [open(os.path.join(d, n)).read() for n in os.listdir(d) if n.startswith('drive_')]\n",
    "fresing_render/core/drive_car.py": "WHEELS = 4\n",
    "fresing_render/core/rows.py": "import dataclasses\n\n\n@dataclasses.dataclass\nclass Row:\n    joint: str\n    stage: str\n\n\n"
                                   "class Car:\n    follows = 'exact'\n\n    def way(self):\n        return self.follows\n\n\n"
                                   "class Truck(Car):\n    axles = 3\n\n    def load(self):\n        return self.axles\n",
    "fresing_render/core/text.py": "def used():\n    return 1\n\n\ndef beside():\n    return 2\n",
    "fresing_render/data/sizes.txt": "1\n2\n",
    "fresing_render/data/models/a.step": "a\n",
    "fresing_render/data/loose/l.txt": "loose\n",
    "tests/helper.py": "WANT = 16\n",
    "tests/test_volume.py": "import os\nimport sys\nsys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))\nfrom helper import WANT\n"
                            "from fresing_render.core.box import Box\n\n\ndef test_volume():\n    assert round(Box(200).volume()) == WANT\n",
    "tests/test_files.py": "import os\nimport sys\nsys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))\n"
                           "from fresing_render.core import box\n\n\ndef test_files():\n    assert box.sizes() and not box.extra() and box.models()\n",
    "tests/test_program.py": "import os\nimport subprocess\nimport sys\nROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\n\n\n"
                             "def test_program():\n    p = subprocess.run([sys.executable, '-m', 'fresing_render.core.worker'], cwd=ROOT, capture_output=True, text=True)\n"
                             "    assert p.stdout.startswith('0.6')\n",
    "tests/test_shell.py": "import os\nimport subprocess\nROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\n\n\n"
                           "def test_shell():\n    assert subprocess.run(['cat', os.path.join(ROOT, 'fresing_render', 'data', 'loose', 'l.txt')], capture_output=True).stdout\n",
    "tests/test_git.py": "import os\nimport subprocess\n\n\ndef test_git():\n    subprocess.run(['git', 'status'], cwd=os.path.dirname(__file__), capture_output=True)\n",
    "tests/test_hidden.py": "import os\nimport subprocess\nimport sys\n\n\ndef test_hidden():\n"
                            "    subprocess.run([sys.executable, '-c', 'pass', os.path.abspath(__file__)], env={'PATH': os.environ['PATH']})\n",
    "tests/test_kinds.py": "import os\nimport sys\nsys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))\n"
                           "from fresing_render.blender import drive\n\n\ndef test_kinds():\n    assert drive._load_kinds()\n",
    "tests/test_rows.py": "import os\nimport sys\nsys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))\n"
                          "from fresing_render.core.rows import Row, Truck\n\n\ndef test_rows():\n    assert Row('a', 'b').joint == 'a'\n"
                          "    t = Truck()\n    assert (t.way(), t.load()) == ('exact', 3)\n",
    "tests/test_source.py": "import inspect\nimport os\nimport sys\nsys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))\n"
                            "from fresing_render.core import text\n\n\ndef test_source():\n    assert text.used() and 'children' not in inspect.getsource(text)\n",
    "tests/test_idle.py": "import pytest\n\n\ndef test_idle():\n    pytest.skip('not on this machine')\n",
    "tests/test_red.py": "def test_red():\n    assert 0\n",
}
TESTS = ["tests/" + n for n in ("test_volume.py", "test_files.py", "test_program.py", "test_shell.py", "test_git.py", "test_hidden.py", "test_red.py", "test_kinds.py",
                             "test_rows.py", "test_source.py", "test_idle.py")]


def _write(root, files):
    for p, text in files.items():
        os.makedirs(os.path.dirname(root / p), exist_ok=True)
        (root / p).write_text(text, encoding="utf-8")


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    """(the made-up app, its records) – recorded once"""
    root = tmp_path_factory.mktemp("app") / "somebody" / "repo"
    _write(root, APP)
    g = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com"]
    for a in (["init", "-q"], ["add", "."], ["commit", "-q", "-m", "x"]):
        subprocess.run(g + a, cwd=root, check=True)
    store = tmp_path_factory.mktemp("store")
    code = tr.cmd_local(str(store), [str(root / t) for t in TESTS], False, "", 4, root=str(root))
    assert code == 1                                   # test_red.py
    return root, tr.Records.read(str(next(store.glob("*.zip"))))


def runs(app, changes=None, gone=()):
    """The tests that would run after ``changes`` {file: (old, new) or the whole new text}; the app is put back."""
    root, rec = app
    was = {}
    try:
        for p, c in (changes or {}).items():
            q = root / p
            was[p] = q.read_text(encoding="utf-8") if q.exists() else None
            if isinstance(c, tuple):
                assert was[p].count(c[0]) == 1, (p, c[0])
                c = was[p].replace(*c)
            _write(root, {p: c})
        for p in gone:
            was[p] = (root / p).read_text(encoding="utf-8")
            os.remove(root / p)
        plan = tr.decide(tr.state_of(str(root)), [rec], {"T:" + t: 1.0 for t in TESTS})
    finally:
        for p, text in was.items():
            if text is None:
                os.remove(root / p)
            else:
                _write(root, {p: text})
    for d in plan.values():
        assert not d["careful"] or d["own"]            # what the careful way keeps, the other keeps too
    return {t[len("T:tests/test_"):-3] for t, d in plan.items() if not d["own"]}


NEVER = {"git", "hidden", "red", "idle"}               # asks git, starts a program without the recorder, was red, tested nothing
EVERY = {"volume", "files", "program", "shell", "kinds", "rows", "source"}


def test_nothing_changed_keeps_what_can_be_kept(app):
    assert runs(app) == NEVER


UNITS, BOX, ROWS = "fresing_render/core/units.py", "fresing_render/core/box.py", "fresing_render/core/rows.py"


@pytest.mark.parametrize("change, more", [
    ({UNITS: ("CM = 0.01", "CM = 0.1")}, {"volume"}),                                   # one wrong factor, far away
    ({UNITS: ("INCH = 0.0254", "INCH = 0.254")}, {"program"}),                          # used in another program only
    ({UNITS: ("x * CM", "x / CM")}, {"volume"}),
    ({BOX: ("lid = 2", "lid = 1")}, {"volume"}),                                        # a class value
    ({BOX: ("self.a ** 3", "self.a ** 2")}, {"volume"}),
    ({BOX: ("from . import units", "from . import other as units")}, {"volume"}),       # another file behind the name
    ({"fresing_render/core/worker.py": ("feet(2)", "feet(3)")}, {"program"}),
    ({"fresing_render/data/sizes.txt": "1\n"}, {"files"}),
    ({"fresing_render/data/extra.txt": "x"}, {"files"}),                                # it asked, and it was not there
    ({"fresing_render/data/models/b.step": "b"}, {"files"}),                            # a new file in a folder it lists
    ({"fresing_render/data/loose/l.txt": "x"}, {"shell"}),                                # read by a program that is not Python
    ({"fresing_render/core/drive_boat.py": "x = 1\n"}, {"kinds"}),                       # the start looks for files called that
    ({"tests/helper.py": "WANT = 8\n"}, {"volume"}),
    ({"tests/test_volume.py": ("Box(200)", "Box(100)")}, {"volume"}),
    # what the independent tester found (each was kept as green before):
    ({ROWS: ("    joint: str\n    stage: str", "    stage: str\n    joint: str")}, {"rows"}),                 # the order of the fields
    ({ROWS: ("    axles = 3", "    axles = 3\n    follows = 'loose'")}, {"rows"}),                          # hides the base's value
    ({BOX: ("def extra()", "def int(x):\n    return 0\n\n\ndef extra()")}, {"files"}),                    # hides Python's own
    ({UNITS: ("def feet", "globals().update(CM=1)\n\n\ndef feet")}, {"volume", "program", "files"}),      # a first line of its own in the file
    ({UNITS: ("def feet", "metres = str\n\n\ndef feet")}, {"volume"}),                                    # a second thing of that name
    ({"fresing_render/core/text.py": ("return 2", "return children")}, {"source"}),                        # the test reads the file's text
    ({"tests/fresing_render/__init__.py": ""}, EVERY),                                                     # hides the app
    ({"tests/statistics.py": "x = 1\n"}, EVERY),                                                          # hides a module of Python
    ({"tests/conftest.py": "import sys\n"}, EVERY),   # counts for every test
    ({"tools/requirements-dev.txt": "numpy==1\n"}, EVERY),
])
def test_a_change_to_something_it_uses_makes_it_run(app, change, more):
    assert runs(app, change) == NEVER | more


@pytest.mark.parametrize("change", [
    {"fresing_render/core/other.py": "def nobody():\n    return 2\n"},
    {UNITS: ("NOT_USED = 3", "NOT_USED = 4")},
    {"fresing_render/__init__.py": ('"0.2.1"', '"0.2.2"')},                             # the merge train's version number
    {"docs/guide.md": "new\n"},
    {"fresing_render/core/new.py": "x = 1\n"},                                          # not one of the names it looks for
])
def test_a_change_to_something_nobody_uses_keeps_them(app, change):
    assert runs(app, change) == NEVER


def test_a_file_that_is_gone(app):
    assert "files" in runs(app, gone=["fresing_render/data/models/a.step"])


def test_the_records_hold_no_path_of_the_machine(app):
    root, rec = app
    text = json.dumps(rec.meta)
    assert "somebody" not in text and str(root) not in text and os.path.expanduser("~") + "/" not in text
    assert not [k for k in rec.meta["keys"] if k[1].startswith("/")]


def test_the_start_line_is_its_own(tmp_path):
    """The first full run at GitHub: a small recording inside a test took the start line of the whole piece away."""
    other = tmp_path / (tr.rec.PTH % 1)                                      # a recording that still runs (process 1 lives)
    old = tmp_path / (tr.rec.PTH % 99999999)                                 # one that was stopped long ago
    other.write_text("import os\n")
    old.write_text("import os\n")
    tr.rec.install_pth(str(tmp_path))
    assert (tmp_path / (tr.rec.PTH % os.getpid())).exists() and not old.exists()
    tr.rec.remove_pth(str(tmp_path))
    assert [p.name for p in tmp_path.iterdir()] == [other.name]


def test_records_of_another_kind_or_python_are_not_used(app, tmp_path):
    _root, rec = app
    for more in ({"v": tr.VERSION + 1}, {"py": "3.99.1"}):
        tr.Records({**rec.meta, **more}, rec.bits).write(str(tmp_path / "r.zip"))
        assert tr.Records.read(str(tmp_path / "r.zip")) is None
    rec.write(str(tmp_path / "r.zip"))
    again = tr.Records.read(str(tmp_path / "r.zip"))
    assert again.bits == rec.bits and [tuple(k) for k in again.meta["keys"]] == [tuple(k) for k in rec.meta["keys"]]


def test_another_list_of_what_blender_calls_keeps_nothing(app):
    root, rec = app
    now, want = tr.state_of(str(root)), {"T:tests/test_volume.py": 1.0}
    had = tr.Records({**rec.meta, "handlers": ["load_post a"]}, rec.bits)
    assert tr.decide(now, [had], want, ["load_post a"])["T:tests/test_volume.py"]["own"]
    for r, handlers in ((had, ["load_post b"]), (had, []), (rec, ["load_post a"])):    # differs, or one is not known
        assert not tr.decide(now, [r], want, handlers)["T:tests/test_volume.py"]["own"]


def test_a_table_another_file_changes_counts(app):
    """Round 2 of the independent tester: a line of one file took an entry out of another file's table, a register() no
    longer put its function in another module's list – nothing in the code of the red test had changed."""
    root, rec = app
    now, want = tr.state_of(str(root)), {"T:tests/test_volume.py": 1.0, "T:tests/test_files.py": 1.0}
    had = tr.Records({**rec.meta, "handlers": ["x"], "data": {UNITS + ":CM": "a"}}, rec.bits)
    assert all(d["own"] for d in tr.decide(now, [had], want, ["x"], {UNITS + ":CM": "a"}).values())
    d = tr.decide(now, [had], want, ["x"], {UNITS + ":CM": "b"})
    assert not d["T:tests/test_volume.py"]["own"] and d["T:tests/test_files.py"]["own"]


def test_the_load_check_sees_the_real_app():
    """What it compares is really there: the app's tables, its lists of functions, what it puts into Blender's menus."""
    pytest.importorskip("bpy")
    bad, handlers, data = tr.start_check(ROOT + os.sep)
    assert not bad and len(handlers) > 100 and len(data) > 5000
    for k in ("core/units.py:KINDS", "blender/maker_workshop.py:AFTER", "blender/ops_import.py:menu_import"):
        assert "fresing_render/" + k in data, k
    assert not set(data) & start.LEFT_OUT


def test_values_as_text_hold_no_address_and_no_folder():
    class Thing:
        __module__ = "fresing_render.x"

        def __init__(self, a):
            self.a, self.me = a, self
    of = start._Text("/home/somebody/repo").of
    assert of({"a": [Thing(1)], "b": {"x", "y"}}) == of({"a": [Thing(1)], "b": {"y", "x"}})
    assert of(Thing(1)) != of(Thing(2)) and of([1, 2]) != of([2, 1]) and of("/home/somebody/repo/x") == start._Text("/other").of("/other/x")
    assert of([print]) != of([len])


def test_what_blender_calls_is_read_from_its_list():
    assert pick.called(["load_post fresing_render.blender.pick._forget", "save_pre other.x"]) == (
        ("load_post", "fresing_render/blender/pick.py", "_forget"),)


def test_every_line_web3d_looks_for_is_known():
    """``web3d.hooks("X")`` finds the files with a line X = … while a test runs: a new X joins test_reach_pick.FOUND."""
    with open(os.path.join(ROOT, "fresing_render", "blender", "web3d.py"), encoding="utf-8") as fh:
        assert set(re.findall(r"""\bhooks\(["'](\w+)["']\)""", fh.read())) == pick.FOUND


def test_only_a_path_can_stand_in_a_record():
    ref = pick.State({"fresing_render/data/a.txt": "1"}, lambda p: None)
    no = {"file:/tmp/fr_x/page.html", "import sys?print(1)", "const M = require('/home/somebody/x.js')", "txt:/home/somebody/x.txt",
          "Users/somebody/x.txt", "fresing_render/?x"}
    yes = {"fresing_render/data/b (é).txt", "tools/new.py", "pyproject.toml"}
    r = {**tr._empty(), "S": no | yes}
    assert pick.clean(r, ref)["asked"] == yes


def test_a_test_that_reads_the_apps_lists_always_runs():
    assert pick.is_guard("for f in functions.FUNCTIONS:") and pick.is_guard("x.bl_rna.properties")
    assert not pick.is_guard("assert box.volume() == 3")


def test_the_tours_list_counts_for_a_test_that_looks_in_it():
    """Every start of the app calls ``tour.find`` (each stop looks whether its name is free): only a test whose own code
    leads there reads the list – else every new tour set would make every test run."""
    src = {"fresing_render/blender/tour.py": "STOPS = []\n\n\ndef find(i):\n    return next((s for s in STOPS if s == i), None)\n\n\n"
                                             "def stop(i):\n    find(i)\n    STOPS.append(i)\n",
           "tests/test_a.py": "from fresing_render.blender import tour\nassert tour.find('x')\n",
           "tests/test_b.py": "from fresing_render.blender import tour\nassert tour\n"}
    s = pick.State({p: str(i) for i, p in enumerate(src)}, lambda p: tr._pieces(src[p].encode()))
    start = {(pick.TOUR, "find"), (pick.TOUR, "stop")}
    for t, reads in (("a", True), ("b", False)):
        dep = {"mods": {pick.TOUR: {"find", "stop"}, f"tests/test_{t}.py": set()}, "whole": set(), "dirs": set(), "trees": set(), "asked": set()}
        assert (("L", "fresing_render/blender/tour_sets", "") in pick.keys(dep, pick.Graph(s), "own", start)) is reads


# ---------------------------------------------------------------------------------------------- each file alone

def test_each_says_what_went_wrong(tmp_path, capfd):
    _write(tmp_path, {"tests/test_ok.py": "def test_ok():\n    pass\n",
                      "tests/test_no.py": "def test_no():\n    assert 1 == 2, 'on purpose'\n",
                      "tests/test_stop.py": "import os\ndef test_a():\n    pass\ndef test_b():\n    os._exit(139)\n"})
    os.environ["PYTHONPATH"], was = os.path.join(ROOT, "tools"), os.environ.get("PYTHONPATH")
    try:
        code = tr.each(["tests/test_ok.py", "tests/test_no.py", "tests/test_stop.py"], ["-p", "ci_shard", "-q"], 3,
                       str(tmp_path / "j.xml"), str(tmp_path / "out"), "test suite 7", root=str(tmp_path))
    finally:
        os.environ.pop("PYTHONPATH") if was is None else os.environ.update(PYTHONPATH=was)
    said = capfd.readouterr().out
    assert code == 1 and "on purpose" in said and "FAILED tests/test_stop.py::test_b - the test process stopped (exit code 139)" in said
    import ci_pytest_summary
    assert "2 failed" in subprocess.run([sys.executable, ci_pytest_summary.__file__, str(tmp_path / "j.xml")], capture_output=True, text=True).stdout
    with lzma.open(next((tmp_path / "out").glob("part-*.xz")), "rt") as fh:
        units = json.load(fh)["units"]
    assert [units[f"T:tests/test_{n}.py"]["ok"] for n in ("ok", "no", "stop")] == [True, False, False]
    assert units["T:tests/test_stop.py"]["red"] == ["tests.test_stop::test_b"]


FULL = ("import os, resource, sys\nsys.path.insert(0, {root!r})\nfrom fresing_render.core import units\n"
        "def test_full():\n    old = resource.getrlimit(resource.RLIMIT_FSIZE)\n    resource.setrlimit(resource.RLIMIT_FSIZE, (1, old[1]))\n"
        "    try:\n        units.metres(1)\n    finally:\n        {back}\n    {after}\n")


@pytest.mark.parametrize("ends", ["room again", "stopped"])
def test_a_full_disk_is_no_error_of_the_recorder(tmp_path, ends):
    """The first full run at GitHub: tests that limit the size of every file got the recorder's own error."""
    text = FULL.format(root=str(tmp_path), back="resource.setrlimit(resource.RLIMIT_FSIZE, old)" if ends == "room again" else "pass",
                       after="units.feet(1)" if ends == "room again" else "os._exit(0)")
    _write(tmp_path, {**{k: v for k, v in APP.items() if k.startswith("fresing_render")}, "tests/test_full.py": text})
    tr.each(["tests/test_full.py"], ["-q"], 1, out=str(tmp_path / "out"), job="s", root=str(tmp_path))
    with lzma.open(next((tmp_path / "out").glob("part-*.xz")), "rt") as fh:
        u = json.load(fh)["units"]["T:tests/test_full.py"]
    if ends == "room again":
        assert u["ok"] and not u["rec"]["B"] and len(u["rec"]["F"][UNITS]) == 3          # the module, metres, feet
    else:
        assert u["rec"] is None or u["rec"]["B"] == ["cut off"]


# ---------------------------------------------------------------------------------------------- after the run

def _part(job, attempt, **units):
    return {"v": tr.VERSION, "job": job, "attempt": attempt, "units": units}


def _u(ok=True, red=(), **k):
    return {"ok": ok, "secs": 10, "cpu": 20.0, "red": list(red), "rec": tr.small(tr._empty()), **k}


def test_parts_of_a_run_are_put_together():
    cut = {"T:a": _u(part=[1], of=2)}, {"T:a": _u(part=[2], of=2)}
    units, red = tr.merge_parts([_part("s1", 1, **cut[0]), _part("s2", 1, **cut[1])])
    assert units["T:a"]["ok"] and units["T:a"]["cpu"] == 40 and not red
    assert not tr.merge_parts([_part("s1", 1, **cut[0])])[0]["T:a"]["ok"]             # half a file is no green result
    units, red = tr.merge_parts([_part("s1", 1, **{"T:b": _u(False, ["b::x"])}), _part("s1", 2, **{"T:b": _u()})])
    assert units["T:b"]["ok"] and red == {"T:b": {"checks": ["b::x"], "again": True}}
    lines = dict(ids=["app.start", "looks.all"], lines={"app.start": 1.0, "looks.all": 3.0})
    units, red = tr.merge_parts([_part("r1", 1, **{"R:pccheck#1": _u(False, ["looks.all"], **lines)}), _part("r2", 1, **{"R:pccheck#1": _u(ids=["web.x"], lines={"web.x": 1})})])
    assert len(units) == 2 and list(red) == ["P:looks.all"] and units["R:pccheck#1 r1"]["lines"] == {"app.start": 5.0, "looks.all": 15.0}


def test_a_red_result_the_skipping_would_have_kept_is_written_down():
    plan = {"T:a": {"cpu": 1.0, "own": "7", "careful": "", "why": ""}, "T:b": {"cpu": 1.0, "own": "", "careful": "", "why": "x"}}
    units, red = tr.merge_parts([_part("s", 1, **{"T:a": _u(False, ["tests.a::test_x"]), "T:b": _u(False, ["tests.b::test_y"])})])
    j = tr.judge(plan, units, red, [])
    assert [m["test"] for m in j["missed"]] == ["T:a"] and j["red"] == 2 and j["own"] == round(20 / 3600, 2)


def _run(n, *missed, at="2026-12-24T10:00:00Z", **k):
    return {"run": n, "attempt": 1, "branch": "b", "at": at, "hours": 10.0, "own": 6.0, "careful": 2.0, "red": len(missed), "load_check_red": False, "missed": list(missed), **k}


def _miss(test, check, again=False):
    return {"test": test, "checks": [check], "own": "7", "careful": "", "again": again}


def test_the_weekly_list_names_a_cause_or_says_unexplained():
    text = tr.week_text([_run(1, _miss("T:tests/test_a.py", "tests.test_a::test_fast")), _run(2, _miss("T:tests/test_b.py", "tests.test_b::test_x", True)),
                         _run(3, _miss("T:tests/test_c.py", "tests.test_c::test_z[1]")), _run(4, _miss("T:tests/test_d.py", "tests.test_d::test_q"))], 7,
                        [{"test": "tests/test_d.py", "run": 4, "cause": "GitHub was down"}], {"test_fast"})
    row = {m[1]: m[2] for m in re.finditer(r"`tests/(test_\w)\.py`.*\| ([^|]+) \|$", text, re.M)}
    assert row["test_a"].startswith("speed check") and row["test_b"].startswith("chance") and row["test_d"] == "GitHub was down"
    assert row["test_c"] == "**unexplained**" and "**1 unexplained**" in text and "24 h (60%)" in text


def test_speed_checks_are_read_from_the_study():
    assert len(tr.speed_checks()) > 10


def test_the_causes_file_reads():
    with open(tr.CAUSES, encoding="utf-8") as fh:
        for k in json.load(fh)["causes"]:
            assert k["test"] and k["cause"]


# ---------------------------------------------------------------------------------------------- the load check and GitHub

def test_no_file_of_the_app_uses_a_name_it_never_makes():
    """Found by the load check on 24 Dec 2026: the Clash check panel used ``hint`` without importing it."""
    bad = []
    for d, _s, names in os.walk(os.path.join(ROOT, "fresing_render")):
        for n in names:
            if n.endswith(".py"):
                with open(os.path.join(d, n), encoding="utf-8") as fh:
                    bad += [f"{n}:{i} {x}" for i, x in start.unknown_names(fh.read())]
    assert not bad
    assert start.unknown_names("def f():\n    return hint(1)\n") == [(2, "hint")]


def _text(name):
    with open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8") as fh:
        return fh.read()


def test_the_trial_changes_nothing_at_github():
    """Every test still runs, nobody waits for the trial, one variable switches it off, and it only looks at full runs."""
    t = _text("tests.yml")
    off = "needs.precheck.outputs.mode == 'full' && vars.FR_REACH != 'off'"
    assert t.count(off) == 3                                                          # suite, real app, the trial job
    job = re.search(r"\n  reach:\n(.*?)\n  \w[\w-]*:\n", t, re.S)[1]
    assert "continue-on-error: true" in job and "|| true" in job
    for needs in re.findall(r"^    needs: (.*)$", t, re.M):
        assert "reach" not in needs
    suite = re.search(r"\n  suite:\n(.*?)\n  \w[\w-]*:\n", t, re.S)[1]
    assert "tools/test_reach.py each" in suite and "$FILES -- -p ci_shard" in suite
    assert 'OUT=""; if [ "$FR_REACH" = on ]' in suite          # switched off: the same tests, nothing recorded


def test_no_code_of_a_branch_runs_with_the_records():
    t = _text("test-reach.yml")
    assert "workflow_run.head_repository.full_name == github.repository" in t and "ref:" not in t
    assert re.search(r"permissions:\n  contents: read\n  actions: read\n\n", t) and "secrets." not in t


def test_collect_reads_one_job_at_a_time_and_keeps_retries_and_shards(monkeypatch, tmp_path):
    records = [_part("a", 1, **{"T:x": _u(False, ["x::bad"], part=[1], of=2)}),
               _part("b", 1, **{"T:x": _u(part=[2], of=2)}),
               _part("a", 2, **{"T:x": _u(part=[1], of=2)})]
    arts = [dict(id=i, name=tr.PART + str(i), expired=False) for i in range(len(records))]
    run = dict(head_repository=dict(full_name=tr.REPO))
    fetched = []
    monkeypatch.setattr(tr, "api", lambda url: dict(artifacts=arts) if "/artifacts?" in url else run)

    def download(i):
        fetched.append(i)
        return {"part.json.xz": lzma.compress(json.dumps(records[i]).encode())}

    def finish(run, parts, plan, out, root):
        assert fetched == [0]                # the second download waits for the first to be consumed
        units, red = tr.merge_parts(parts, compact=True)
        assert fetched == [0, 1, 2]
        assert tr.unpacked(units["T:x"]["rec"]) == tr._empty()
        assert units["T:x"]["ok"] and units["T:x"]["cpu"] == 40
        assert red == {"T:x": {"checks": ["x::bad"], "again": True}}
        return 0

    monkeypatch.setattr(tr, "download", download)
    monkeypatch.setattr(tr, "finish", finish)
    assert tr.cmd_collect("1", str(tmp_path)) == 0
