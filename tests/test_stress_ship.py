"""PC check Stress on the invented work vessel (task 0659c): ``pccheck/stress_ship.py`` (study 0465's maker, moved into
the app with neutral names), the model chosen by FRESING_PCCHECK_STRESS_MODEL, the ship kept between runs by the makers'
hash, a run key of its own, each line's numbers on the ship, and the memory guard. GitHub never makes the 100k ship:
the big sizes are only counted (``--count``), a real model only at the smallest size ("tiny")."""

import json
import os
import re
import subprocess
import sys

import pytest

from fresing_render.pccheck import core, stress
from fresing_render.pccheck.core import OK, Result, Run

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SHIP = os.path.join(ROOT, "fresing_render", "pccheck", "stress_ship.py")

# The private cable-lay demo's equipment words (tests/test_demo_project.py, task 0247) and the study's own words for its
# spread: none may name a part, an assembly or a joint of the public ship.
PRIVATE = re.compile(r"\b(CAROUSEL|TENSIONERS?|CHUTES?|QUADRANT|D-QUADRANT|A-?FRAME|LARS|ROV|CPS|CRADLES?|TRESTLES?|"
                     r"LOADING TOWER|HORN [AB]|ROLLER HIGHWAY|CABLE ENGINE|HANDLING WINCH|TIPPING|A&R|LEBUS|"
                     r"QUAY LOADING|STORAGE CAROUSEL|RADIUS CONTROLLER|SPREAD|ARCH|CABLE[- ]LAY|OVERBOARDING|"
                     r"PRODUCT CABLE)\b", re.I)


def _count(size):
    out = subprocess.run([sys.executable, SHIP, os.devnull, "--size", size, "--count"], check=True,
                         capture_output=True, text=True, timeout=300).stdout
    return json.loads(out.strip().splitlines()[-1])


@pytest.mark.parametrize("size, lo, hi", [("tiny", 2000, 4000), ("25k", 22000, 26000), ("100k", 95000, 105000),
                                          ("100k-simple", 500, 2000)])
def test_every_size_is_counted_without_making_it(size, lo, hi):
    pytest.importorskip("OCP")
    info = _count(size)
    assert lo <= info["placed"] <= hi, info["placed"]
    assert info["unique"] < info["placed"]
    assert "DECK MACHINERY" in info["by_module"] and "DECK CRANE DC-40" in info["by_module"]


def test_the_maker_names_nothing_of_the_private_demo():
    with open(SHIP, encoding="utf-8") as fh:
        text = fh.read()
    names = re.findall(r'"([A-Z][^"]{3,})"', text)                 # part, assembly and joint names
    bad = [n for n in names if PRIVATE.search(n)]
    assert not bad, bad
    assert not PRIVATE.search(text), PRIVATE.search(text).group(0)


@pytest.fixture(scope="module")
def tiny(tmp_path_factory):
    pytest.importorskip("OCP")
    out = tmp_path_factory.mktemp("ship")
    got = {}
    for rev in ("A", "B"):
        step = out / f"ship_{rev}.step"
        info = out / f"ship_{rev}.json"
        subprocess.run([sys.executable, SHIP, str(step), "--size", "tiny", "--revision", rev, "--json", str(info)],
                       check=True, stdout=subprocess.DEVNULL, timeout=300)
        got[rev] = (step, json.loads(info.read_text(encoding="utf-8")))
    return got


def test_the_tiny_ship_is_a_real_assembly_with_neutral_names(tiny):
    step, info = tiny["A"]
    assert info["root"] == "WORK VESSEL WV-130" and info["joints"] >= 10
    text = step.read_text(encoding="utf-8", errors="replace")
    products = re.findall(r"PRODUCT\('([^']*)'", text)
    assert len(products) > 100
    assert not [p for p in products if PRIVATE.search(p)]
    assert any(p.startswith("DECK TURNTABLE") for p in products) and any(p.startswith("STERN GANTRY") for p in products)


def test_the_joint_sheet_names_the_crane_davits_doors_and_the_deck_machinery(tiny):
    step, _info = tiny["A"]
    sheet = json.loads((step.parent / (step.stem + ".joints.json")).read_text(encoding="utf-8"))
    names = [j["name"] for j in sheet["joints"]]
    for end in (": Slew", ": Boom luff", ": Hoist", ": Davit slew", ": Turntable turn", ": Clamp", ": Wheel turn",
                ": Gantry tilt"):
        assert any(n.endswith(end) for n in names), end
    assert not [n for n in names if PRIVATE.search(n)]
    for j in sheet["joints"]:
        assert j["parts"] and all(p.startswith("WORK VESSEL WV-130#1/") for p in j["parts"])


def test_revision_b_changes_a_few_parts(tiny):
    a, b = tiny["A"][1], tiny["B"][1]
    assert a["placed"] == b["placed"] and a["changed_placed"] == 0
    assert 0 < b["changed_placed"] < 0.1 * b["placed"]


# ---------------------------------------------------------------------------------------------------------
# the choice, the key, the numbers
# ---------------------------------------------------------------------------------------------------------

def test_the_model_is_chosen_by_the_environment(monkeypatch):
    monkeypatch.delenv(stress.MODEL_ENV, raising=False)
    monkeypatch.delenv(stress.SMALL_ENV, raising=False)
    assert stress.model_name() == "stress" and stress.ship_size() == "" and stress.model_key() == ""
    stress.check_model_name()
    monkeypatch.setenv(stress.MODEL_ENV, " Ship-100k ")
    assert stress.ship_size() == "100k" and stress.model_key() == "ship-100k"
    monkeypatch.setenv(stress.MODEL_ENV, "ship-25k")
    assert stress.ship_size() == "25k"
    monkeypatch.setenv(stress.SMALL_ENV, "1")                    # tests and a quick look: the tiny ship
    assert stress.ship_size() == "tiny" and stress.model_key() == "ship-25k-small"
    monkeypatch.setenv(stress.MODEL_ENV, "ship-1M")
    with pytest.raises(RuntimeError, match="is not a Stress model – use one of: stress, ship-25k, ship-100k"):
        stress.check_model_name()


def _run(model="", results=()):
    r = Run("0.2.500", "stress", "2026-12-12 10:00", pc={"cpu": "Test", "cores": 6})
    if model:
        r.stress_model = model
    r.results = list(results)
    r.finished = True
    return r


def test_a_ship_run_has_its_own_key_and_is_never_compared_with_the_stress_model():
    assert _run().key == "stress" and _run("ship-100k").key == "stress+ship-100k"
    assert core.slower_factor("stress+ship-100k") == core.slower_factor("stress")       # still a Stress run
    h = {"format": 1, "runs": []}
    h = core.add_to_history(h, core.run_record(_run("", [Result("stress.drag", "d", "0.2.1", status=OK, seconds=1.0)])))
    ship = _run("ship-100k", [Result("stress.drag", "d", "0.2.1", status=OK, seconds=20.0)])
    core.compare(ship, h)
    assert ship.compared_with == "" and "slower" not in ship.results[0].flags
    h = core.add_to_history(h, core.run_record(ship))
    again = _run("ship-100k", [Result("stress.drag", "d", "0.2.1", status=OK, seconds=30.0)])
    core.compare(again, h)
    assert again.compared_with and "slower" in again.results[0].flags                 # against the ship's own run
    assert [r["key"] for r in h["runs"]] == ["stress", "stress+ship-100k"]


def test_each_line_has_its_numbers_on_the_ship():
    from fresing_render.pccheck import checks
    lines = {ln.id: ln for ln in checks.LINES if "stress" in ln.modes}
    assert set(stress.SHIP_MEASURED) <= set(lines)
    for size in ("25k", "100k"):
        for ln in lines.values():
            exp, lim = stress.ship_numbers(ln.id, size, ln.expected, ln.limit)
            assert exp >= ln.expected and lim >= ln.limit and lim > exp, (size, ln.id)
    # measured by study 0465: limit 1.5 x the web machine's whole line
    assert stress.ship_numbers("stress.update", "100k", 70, 150) == (1669, 3130)
    assert stress.ship_numbers("stress.backup", "25k", 2, 10) == (2, 10)              # never tighter than the stress model
    # not measured: scaled by the part count, the graphics-card lines less
    assert stress.ship_numbers("stress.hover", "100k", 3, 15) == (27, 135)
    assert stress.ship_numbers("stress.render", "100k", 20, 40) == (40, 80)
    assert stress.ship_numbers("stress.hover", "tiny", 3, 15) == (3, 15)             # the small form: as it was


def test_the_run_takes_longer_on_the_ship(monkeypatch):
    monkeypatch.delenv(stress.SMALL_ENV, raising=False)
    monkeypatch.delenv(stress.MODEL_ENV, raising=False)
    plain = stress.minutes_expected()
    monkeypatch.setenv(stress.MODEL_ENV, "ship-100k")
    big = stress.minutes_expected()
    assert 50 <= big <= 120 and big > 3 * plain                 # the brief: "about 1–1.5 h" on the box


def test_the_lines_own_pass_marks_grow_with_the_ship(monkeypatch):
    monkeypatch.delenv(stress.SMALL_ENV, raising=False)
    monkeypatch.delenv(stress.MODEL_ENV, raising=False)
    assert stress.bound(15.0) == 15.0
    monkeypatch.setenv(stress.MODEL_ENV, "ship-100k")
    assert stress.bound(15.0) == 135.0
    monkeypatch.setenv(stress.SMALL_ENV, "1")
    assert stress.bound(15.0) == 15.0


def test_the_memory_guard_stops_with_one_plain_line():
    assert stress.memory_problem("100k", 30000) == "" and stress.memory_problem("100k", None) == ""
    assert stress.memory_problem("tiny", 100) == ""
    text = stress.memory_problem("100k", 12 * 1024)
    assert text.startswith("not enough free memory for the 100k ship: 12.0 GB free, it needs about 20 GB")
    assert "\n" not in text and stress.memory_problem("25k", 8 * 1024)


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="read from /proc/meminfo here; Windows: CI")
def test_the_free_memory_is_read():
    free = stress.available_memory_mb()
    assert free is not None and 100 < free < 10 ** 7


def test_the_ship_is_made_once_and_kept(tmp_path, monkeypatch):
    made = []

    def make(out, revision="A", size=""):
        made.append((size, revision))
        base = os.path.splitext(out)[0]
        for path, text in ((out, "STEP"), (base + ".joints.json", "{}"),
                           (base + ".info.json", json.dumps({"placed": 10, "revision": revision}))):
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
        return {}

    step, info, now = stress.kept_ship(str(tmp_path), "tiny", "A", make=make)
    assert now and made == [("tiny", "A")] and info["placed"] == 10 and os.path.isfile(step)
    step2, _info, now = stress.kept_ship(str(tmp_path), "tiny", "A", make=make)
    assert not now and step2 == step and len(made) == 1                              # kept
    stress.kept_ship(str(tmp_path), "tiny", "B", make=make)                         # revision B kept beside it
    assert len(made) == 2 and len(os.listdir(tmp_path)) == 2
    monkeypatch.setattr(stress, "_sources_hash", lambda: "changedmaker")            # a changed maker: made again
    step3, _info, now = stress.kept_ship(str(tmp_path), "tiny", "A", make=make)
    assert now and step3 != step and not os.path.exists(step) and len(made) == 3
    assert sorted(os.listdir(tmp_path))[0].endswith("-changedmaker")

    def broken(out, revision="A", size=""):
        raise RuntimeError("cancelled")
    monkeypatch.setattr(stress, "_sources_hash", lambda: "other")
    with pytest.raises(RuntimeError):
        stress.kept_ship(str(tmp_path), "tiny", "A", make=broken)
    assert not os.path.isdir(stress.ship_folder(str(tmp_path), "tiny", "A"))        # half made: never kept


def test_the_makers_hash_follows_the_makers():
    h = stress._sources_hash()
    assert re.fullmatch(r"[0-9a-f]{12}", h) and stress._sources_hash() == h
