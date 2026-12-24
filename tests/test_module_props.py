"""Task 0880b: a module's own settings in the project (``SCENE_PROPS`` / ``MAKER_PROPS`` / ``JOINT_PROPS`` /
``STEP_PROPS``, ``blender/module_props.py``). What must not happen – a name used twice, a list on a joint, a group
class written twice – is said here before the app's start stops on it; an invented module goes through save, open, copy,
model update, undo and projects of an app without it in programs of its own (``tests/module_props_child.py``).

A lane run of a module that declares settings runs this file (``tools/ci_groups.LANE_MARKS``)."""

import ast
import os
import re
import subprocess
import sys
import types

import pytest

bpy = pytest.importorskip("bpy")
from bpy.props import (CollectionProperty, EnumProperty, FloatProperty, FloatVectorProperty, IntProperty,  # noqa: E402
                       PointerProperty, StringProperty)

import fresing_render  # noqa: E402
from fresing_render.blender import module_props as MP  # noqa: E402
from fresing_render.blender import props, units_fields  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHILD = os.path.join(HERE, "module_props_child.py")
BLENDER = os.environ.get("FRESING_TEST_BLENDER",
                         os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender"))


# ---------------------------------------------------------------------------------------------------------------------
# the app as it is
# ---------------------------------------------------------------------------------------------------------------------

def test_every_modules_settings_fit():
    """The start's own check: no name twice, none props.py has, no list on a joint or step. Every module with one of the
    lines gives something, and its groups are registered before the class that holds them."""
    found = MP.gather()
    assert {m for m in found.values()} == set(MP.modules())
    order = props.all_classes()
    assert len({c.__name__ for c in order}) == len(order)
    assert [c for c in order if c in props.CLASSES] == list(props.CLASSES)          # nothing in props.py moves
    for i, cls in enumerate(order):
        for t in MP._types(cls):
            assert t in order[:i], f"{t.__name__} must be registered before {cls.__name__}, which holds it"


def _astray(text: str, rel: str) -> list:
    """The lines of a file that name one of the places but are not found by the start."""
    out = []
    tree = ast.parse(text)
    here = os.path.dirname(rel) == "blender" and not os.path.basename(rel).startswith("_")
    for n in ast.walk(tree):
        targets = n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, ast.AnnAssign) else []
        names = {x.id for t in targets for x in ast.walk(t) if isinstance(x, ast.Name)} & set(MP.PLACES)
        plain = n in tree.body and len(targets) == 1 and isinstance(targets[0], ast.Name)
        if names and not (here and plain):
            out.append(f"{rel}:{n.lineno}: {', '.join(sorted(names))} is not found here – write it by itself at the start "
                       "of a line, in a module right in blender/")
    return out


def test_every_line_is_where_the_start_finds_it():
    pkg = os.path.join(ROOT, "fresing_render")
    out = []
    for folder, _dirs, files in os.walk(pkg):
        for f in files:
            if f.endswith(".py"):
                with open(os.path.join(folder, f), encoding="utf-8") as fh:
                    text = fh.read()
                if any(line in text for line in MP.PLACES):
                    out += _astray(text, os.path.relpath(os.path.join(folder, f), pkg).replace(os.sep, "/"))
    assert out == [], "\n".join(out)


@pytest.mark.parametrize("rel, text, found", [
    ("blender/a.py", "SCENE_PROPS = {}", True), ("blender/a.py", "STEP_PROPS: dict = {}", True),
    ("blender/steps/a.py", "STEP_PROPS = {}", False), ("core/a.py", "SCENE_PROPS = {}", False),
    ("blender/_a.py", "SCENE_PROPS = {}", False), ("blender/a.py", "if 1:\n    SCENE_PROPS = {}", False),
    ("blender/a.py", "SCENE_PROPS, JOINT_PROPS = {}, {}", False)])
def test_a_line_the_start_would_miss(rel, text, found):
    assert (_astray(text, rel) == []) == found


def test_no_property_group_is_written_twice():
    """In the whole package, not only the modules of blender/ the start looks at (0837b and 0839b both had an FRShip)."""
    texts = {}
    for folder, dirs, files in os.walk(os.path.join(ROOT, "fresing_render")):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in files:
            if f.endswith(".py"):
                with open(os.path.join(folder, f), encoding="utf-8") as fh:
                    texts[os.path.relpath(os.path.join(folder, f[:-3]), ROOT).replace(os.sep, "/")] = fh.read()
    assert sum(len(MP.GROUP_CLASS.findall(t)) for t in texts.values()) > 100
    assert MP.twice(texts) == []


def test_a_module_that_names_its_groups_in_classes_too_registers_them_once():
    every = fresing_render._all_classes()
    assert not set(props.all_classes()) & set(every)


# ---------------------------------------------------------------------------------------------------------------------
# what stops the start
# ---------------------------------------------------------------------------------------------------------------------

def _hosts():
    """Classes that stand for the ones in props.py."""
    out = {}
    for cname, _words, _groups in MP.PLACES.values():
        out[cname] = type(cname, (bpy.types.PropertyGroup,), {"__annotations__": {"there": IntProperty()}})
    return out


def _package(monkeypatch, files: dict) -> str:
    pkg = types.ModuleType("fr0880b_pkg")
    pkg.__path__ = []
    monkeypatch.setitem(sys.modules, "fr0880b_pkg", pkg)
    for name, attrs in files.items():
        mod = types.ModuleType(f"fr0880b_pkg.{name}")
        mod.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, f"fr0880b_pkg.{name}", mod)
    return "fr0880b_pkg"


class FR0880bItem(bpy.types.PropertyGroup):
    size: FloatProperty()


def _gather(monkeypatch, files, hosts=None, seen=None):
    return MP.gather(names=list(files), package=_package(monkeypatch, files), hosts=hosts or _hosts(), seen=seen)


def test_the_settings_go_on_their_classes_in_a_fixed_order(monkeypatch):
    hosts, seen = _hosts(), {}
    files = {"a": {"SCENE_PROPS": {"zeta": IntProperty(), "alpha": CollectionProperty(type=FR0880bItem)}},
             "b": {"SCENE_PROPS": {"beta": units_fields.shown_in(FloatProperty(name="Beta", unit="LENGTH"), "distance")},
                   "JOINT_PROPS": {"alpha": StringProperty()}, "STEP_PROPS": {"alpha": IntProperty()},
                   "MAKER_PROPS": {"alpha": PointerProperty(type=FR0880bItem)}}}
    got = _gather(monkeypatch, files, hosts, seen)
    assert list(hosts["FRSceneSettings"].__annotations__) == ["there", "zeta", "alpha", "beta", "beta_u", "beta_u_i"]
    assert list(hosts["FRJoint"].__annotations__) == ["there", "alpha"]
    assert got[("FRSceneSettings", "zeta")] == "a" and got[("FRSceneSettings", "beta_u")] == "b"
    assert got[("FRJoint", "alpha")] == "b"
    before = {n: dict(c.__annotations__) for n, c in hosts.items()}
    assert _gather(monkeypatch, files, hosts, seen) == got                       # again: nothing changes
    assert {n: dict(c.__annotations__) for n, c in hosts.items()} == before
    for key in [k for k in units_fields.TWINS if ".beta_u" in k]:
        del units_fields.TWINS[key]
    units_fields._NAMES.pop(("FRSceneSettings", "beta"))


@pytest.mark.parametrize("files, says", [
    ({"a": {"SCENE_PROPS": {"one": IntProperty()}}, "b": {"SCENE_PROPS": {"one": IntProperty()}}},
     "'one' of the project (scene.fresing) is declared twice (a.py and b.py)"),
    ({"a": {"SCENE_PROPS": {"there": IntProperty()}}}, "'there' in a.py SCENE_PROPS is already a setting"),
    ({"a": {"JOINT_PROPS": {"name": StringProperty()}}}, "a name Blender or props.py uses itself on a joint"),
    ({"a": {"SCENE_PROPS": {"keys": IntProperty()}}}, "a name Blender or props.py uses itself"),
    ({"a": {"SCENE_PROPS": {"_one": IntProperty()}}}, "'_one' is no name for a setting"),
    ({"a": {"SCENE_PROPS": {"two words": IntProperty()}}}, "'two words' is no name for a setting"),
    ({"a": {"SCENE_PROPS": {"one": 3}}}, "'one' is no Blender property"),
    ({"a": {"SCENE_PROPS": [("one", IntProperty())]}}, "a.py SCENE_PROPS is no dict"),
    ({"a": {}}, "but no such name after its import"),
    ({"a": {"JOINT_PROPS": {"parts": CollectionProperty(type=FR0880bItem)}}}, "A joint takes plain settings only"),
    ({"a": {"JOINT_PROPS": {"part": PointerProperty(type=bpy.types.Object)}}}, "A joint takes plain settings only"),
    ({"a": {"STEP_PROPS": {"one": PointerProperty(type=FR0880bItem)}}}, "An animation step takes plain settings only"),
    ({"a": {"SCENE_PROPS": {"far": units_fields.shown_in(FloatProperty(), "distance")}},
      "b": {"SCENE_PROPS": {"far_u": IntProperty()}}}, "'far_u' of the project (scene.fresing) is declared twice"),
    ({"a": {"SCENE_PROPS": {"far": units_fields.shown_in(FloatProperty(), "nokind")}}}, "'nokind' is no kind of unit"),
    ({"a": {"SCENE_PROPS": {"x" * 64: IntProperty()}}}, "is longer than 63 letters"),
    ({"a": {"SCENE_PROPS": {"x" * 60: units_fields.shown_in(FloatProperty(), "distance")}}}, "is longer than 63 letters"),
    ({"a": {"SCENE_PROPS": {"one": CollectionProperty(type=int)}}}, "the type= of 'one' is no PropertyGroup class"),
    ({"a": {"JOINT_PROPS": {"one": IntProperty(get=lambda s: 1, set=lambda s, v: None)}}}, "has a get= / set= of its own"),
    ({"a": {"STEP_PROPS": {"one": EnumProperty(items=[("A", "A", "")], options={"ENUM_FLAG"})}}}, "is a set of ticks"),
    ({"a": {"STEP_PROPS": {"one": StringProperty(subtype="BYTE_STRING")}}}, "is a set of ticks, bytes or a matrix"),
    ({"a": {"STEP_PROPS": {"one": FloatVectorProperty(size=(4, 4))}}}, "is a set of ticks, bytes or a matrix"),
])
def test_what_stops_the_start(monkeypatch, files, says):
    hosts = _hosts()
    with pytest.raises(RuntimeError) as exc:
        _gather(monkeypatch, files, hosts)
    assert str(exc.value).startswith("Fresing settings: ") and says in str(exc.value), exc.value
    assert all(list(c.__annotations__) == ["there"] for c in hosts.values())     # nothing half put in


def test_two_groups_with_one_class_name():
    one = "class FRShip(bpy.types.PropertyGroup):\n    pass\n"
    assert MP.twice({"props": one, "a": "class FRShip:\n    pass\n"}) == []         # (a plain class is no matter)
    assert "FRShip is written twice in props.py" in MP.twice({"props": one + one})[0]
    assert "in a.py and props.py" in MP.twice({"props": one, "a": one.replace("bpy.types.", "")})[0]


def test_the_groups_come_before_what_holds_them_and_none_holds_itself():
    class FR0880bInner(bpy.types.PropertyGroup):
        size: FloatProperty()

    class FR0880bOuter(bpy.types.PropertyGroup):
        inner: PointerProperty(type=FR0880bInner)

    class FR0880bLate(bpy.types.PropertyGroup):                    # stands after the host in props.py's list
        pass

    class FR0880bUser(bpy.types.PropertyGroup):
        late: PointerProperty(type=FR0880bLate)

    class FR0880bHost(bpy.types.PropertyGroup):
        outer: CollectionProperty(type=FR0880bOuter)
        user: PointerProperty(type=FR0880bUser)

    found = {("FR0880bHost", "outer"): "a", ("FR0880bHost", "user"): "a"}
    got = [c.__name__[7:] for c in MP.ordered((FR0880bHost, FR0880bLate), found)]
    assert got == ["Inner", "Outer", "Late", "User", "Host"]
    FR0880bInner.__annotations__["back"] = CollectionProperty(type=FR0880bHost)
    with pytest.raises(RuntimeError, match="a property group cannot hold itself"):
        MP.ordered((FR0880bHost, FR0880bLate), found)


def test_a_modules_group_with_the_name_of_one_in_props():
    twin = type("FRJoint", (bpy.types.PropertyGroup,), {"__module__": "fresing_render.blender.other"})
    host = type("FR0880bHost2", (bpy.types.PropertyGroup,), {"__annotations__": {"x": PointerProperty(type=twin)}})
    with pytest.raises(RuntimeError, match="FRJoint of other.py has the name of one in props.py"):
        MP.ordered((props.FRJoint, host), {("FR0880bHost2", "x"): "other"})


def test_a_lane_run_of_a_declaring_module_runs_these_checks(tmp_path):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import ci_groups as G
    text = "\n".join(("import bpy", "SCENE_PROPS = {}"))
    hit = {t for mark, tests, _what in G.LANE_MARKS if mark.search(text) for t in tests}
    assert hit == {"tests/test_module_props.py", "tests/test_compat_fields.py"}
    for line in MP.PLACES:
        assert any(mark.search(f"{line}: dict = {{}}") for mark, _t, _w in G.LANE_MARKS), line


# ---------------------------------------------------------------------------------------------------------------------
# an invented module through a project's life
# ---------------------------------------------------------------------------------------------------------------------

def _run(work, mode, blender=False):
    first = [BLENDER, "-b", "--factory-startup", "--python"] if blender else [sys.executable]
    r = subprocess.run([*first, CHILD, "--", ROOT, str(work), mode], capture_output=True, text=True, timeout=300,
                       encoding="utf-8", errors="replace")
    out = r.stdout + r.stderr
    done = re.search(r"^DONE (\d+)", out, re.M)
    assert done is not None, out[-3000:]
    checks = re.findall(r"^CHECK (.+?) (ok|FAIL.*)$", out, re.M)
    bad = [c for c in checks if c[1] != "ok"]
    assert done.group(1) == "0" and not bad, (bad, out[-3000:])
    return len(checks)


@pytest.fixture(scope="module")
def life(tmp_path_factory):
    """The folder with before.blend (the same settings written in props.py), without.blend (an app without them) and
    with.blend (the module found by name)."""
    work = tmp_path_factory.mktemp("module_props")
    _run(work, "before")
    _run(work, "without")
    return work, _run(work, "with")


def test_saved_opened_copied_and_updated(life):
    assert life[1] >= 23


def test_an_app_without_the_module_loses_nothing(life):
    assert _run(life[0], "without") == 2
    assert _run(life[0], "with") == 1


def test_undo_and_redo(life):
    """Only where a real Blender is (a web machine): GitHub's pytest pieces have none. No ``skip`` there: a piece with
    two skipped tests is red, and which files share a piece changes with every task."""
    if not os.path.isfile(BLENDER):
        print("not checked here: undo needs a real Blender")
        return
    assert _run(life[0], "undo", blender=True) == 2
