"""Task 0585e: the app's classes are found by name (``fresing_render/blender/registry.py``), not listed in
``fresing_render/__init__.py``.

``tests/data/registration_order_0585e.json`` is the registered order of ``main`` at 0.2.451 (929 classes, recorded
before the change). The classes that are in both keep that order exactly – so a class added or removed later does not
make this test fail, but anything that moves an existing class does (sub-panel order, the left panel, Make's popovers,
a property group before its user).
"""

import json
import os
import sys
import textwrap

import pytest

from fresing_render.blender import registry

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.path.join(os.path.dirname(HERE), "fresing_render", "blender")


def test_the_order_of_main_at_0_2_451_is_kept():
    bpy = pytest.importorskip("bpy")  # noqa: F841
    import fresing_render
    with open(os.path.join(HERE, "data", "registration_order_0585e.json"), encoding="utf-8") as f:
        before = json.load(f)
    now = [c.__name__ for c in fresing_render._all_classes()]
    assert len(now) == len(set(now)), "a class is registered twice"
    common = set(before) & set(now)
    assert len(common) > 800
    assert [n for n in now if n in common] == [n for n in before if n in common]


def test_every_module_that_declares_classes_is_found_or_opts_out():
    found = set(registry.found(BLENDER))
    for entry in sorted(os.listdir(BLENDER)):
        if not entry.endswith(".py") or entry.startswith("_"):
            continue
        with open(os.path.join(BLENDER, entry), encoding="utf-8") as f:
            text = f.read()
        declares = any(line.startswith(("CLASSES =", "CLASSES:", "PANELS =")) for line in text.splitlines())
        opts_out = "\nREGISTERS_ITSELF = True" in text
        assert (entry[:-3] in found) == (declares and not opts_out), entry


def test_the_order_is_the_old_chain_then_by_name():
    names = registry.found(BLENDER)
    old = [n for n in names if n in registry.BEFORE_0585E]
    assert names[:len(old)] == [n for n in registry.BEFORE_0585E if n in names]
    rest = names[len(old):]
    assert rest == sorted(rest)
    assert "ops_workspace" in rest and "panels" in rest and "lock" in rest   # placed first by _all_classes


def test_a_new_module_needs_no_edit(tmp_path, monkeypatch):
    """A module added to the folder is registered with its CLASSES then PANELS; one that registers itself is not;
    a class two modules list comes once, at its first place; files without CLASSES are not imported."""
    pkg = tmp_path / "fr0585e_pkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "ops_zebra.py").write_text(textwrap.dedent("""
        class A: pass
        class B: pass
        class P: pass
        CLASSES = (A, B)
        PANELS = (P,)
    """))
    (pkg / "ui_alpha.py").write_text(textwrap.dedent("""
        from .ops_zebra import B
        class C: pass
        CLASSES = (C, B)
    """))
    (pkg / "own.py").write_text("class D: pass\nREGISTERS_ITSELF = True\nCLASSES = (D,)\n")
    (pkg / "helper.py").write_text("raise RuntimeError('never imported')\n")
    (pkg / "ui.py").write_text("class E: pass\nCLASSES = (E,)\n")      # a name of the old chain comes first
    monkeypatch.syspath_prepend(str(tmp_path))
    try:
        assert registry.found(str(pkg)) == ["ui", "ops_zebra", "ui_alpha"]
        got = [c.__name__ for c in registry.classes(package="fr0585e_pkg", folder=str(pkg))]
        assert got == ["E", "A", "B", "P", "C"]
    finally:
        for key in [k for k in sys.modules if k.startswith("fr0585e_pkg")]:
            del sys.modules[key]
