"""1050e. Compare the work done on real rows with the literal tree walk."""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import stress_app  # noqa: E402


def test_in_turn():
    cases = list(stress_app.cases(["a", "b"], 10, [3000, 25000, 100000]))
    assert len(cases) == 120 == len(set(cases))
    for a, b in zip(cases[::2], cases[1::2]):
        assert a[:3] == b[:3] and (a[4], b[4]) == ("a", "b")
    assert {row[:2] for row in cases} == {(n, p) for n in (3000, 25000, 100000) for p in (0, 1)}


def test_one_lookup_of_panels(tmp_path, monkeypatch):
    from fresing_render.blender import registry
    (tmp_path / "example.py").write_text("PANELS = ()")
    declarations, calls = registry._DECLARES, []

    def search(text):
        calls.append(text)
        return declarations.search(text)

    monkeypatch.setattr(registry, "_DECLARES", SimpleNamespace(search=search))
    registry.found(str(tmp_path)).clear()
    assert registry.found(str(tmp_path)) == ["example"]
    assert len(calls) == 1


def test_one_read_of_the_cab_front():
    pytest.importorskip("bpy")
    from fresing_render.core.vehicles import cab_kit
    import numpy as np
    calls = []

    def surface(y, z):
        calls.append(1)
        return 2. - np.asarray(y) ** 2 + np.asarray(z) * .5

    slot = cab_kit.front_slot(SimpleNamespace(front_at=surface), "test",
                              [(-1, 0), (1, 0), (1, 1), (-1, 1)], (0, 1), 3, back=1.5)
    assert slot.at == (2.25, 0., .5)
    assert slot.bow == ((-1., -.75), (0., 0.), (1., -.75))
    assert slot.lean == ((-.5, -.247), (0., 0.), (.5, .244))
    assert len(calls) == 1


def test_one_kind_read_per_object():
    pytest.importorskip("bpy")
    from fresing_render.blender import build, logic
    calls = []

    class Part:
        parent = None

        def get(self, key):
            calls.append(key)
            return "part" if key == build.PROP_KIND else None

    logic.Tree(SimpleNamespace(objects=[Part() for _ in range(100)]))
    assert calls.count(build.PROP_KIND) == 100


def test_pack_projects_use_the_registered_tour(monkeypatch):
    from fresing_render.blender import tour
    from fresing_render.core import assets_registry, tour_files
    expected = tour_files.sets()
    assert expected == list(tour.SETS)
    monkeypatch.setattr(assets_registry, "tour_sets", lambda: pytest.fail("parsed the tour again"))
    assert assets_registry._projects()[:len(expected)] == expected


def test_measure_command_does_not_run_the_pc_check(monkeypatch):
    import ci_stress
    calls = []
    monkeypatch.setattr(stress_app, "compare", lambda *args: calls.append(args))
    assert ci_stress.main(["--measure", "rows", "one", "two"]) == 0
    assert calls == [("rows", ["one", "two"], 10, (3000, 25000, 100000))]
    assert ci_stress.main(["--measure", "small", "one", "--small", "--runs", "1"]) == 0
    assert calls[-1] == ("small", ["one"], 1, (3000,))
    for args in (["--measure", "rows"], ["--measure", "rows", "one", "--runs", "0"],
                 ["--measure", "rows", "one", "--out", "pc"], ["--runs", "2"]):
        with pytest.raises(SystemExit) as exc:
            ci_stress.main(args)
        assert exc.value.code == 2


def test_measure_never_overwrites_a_previous_run(tmp_path):
    path = tmp_path / "run.jsonl"
    path.write_text("first run")
    with pytest.raises(FileExistsError):
        stress_app.compare(path, [Path(__file__).resolve().parents[1]], runs=1)
    assert path.read_text() == "first run"
