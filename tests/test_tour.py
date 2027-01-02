"""Test tour (task 0059): the stops are complete, the tour builds, every stop's Go sets its project up and its number
check passes, OK / Problem / note and Copy results, the automatic run (PC check mode Tour) with pictures.

The whole automatic run (every stop rendered, the report) runs in the real Blender on GitHub: tools/ci_real_app.py
"tour"; here it runs for a few stops.
"""

import glob
import json
import os
from statistics import median

import pytest
import steady

from tools import ci_slow
from fresing_render.blender import tour
from fresing_render.importer import packed
from fresing_render.pccheck import core

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


# ---------------------------------------------------------------------------
# without Blender
# ---------------------------------------------------------------------------

def test_every_stop_is_complete():
    ids = [s.id for s in tour.STOPS]
    assert len(ids) == len(set(ids)), "two stops with the same id"
    assert 20 <= len(tour.STOPS) <= 450         # 324 after 0626b; 321 after 0916b; 261 after 0846c + 0847a; 202 after 0535 + main of 13 Dec; 151 after 0523; 111 after 0319; 110 after 0299 + 0274; 104 after 0298 + 0293; 101 after 0298; 91 after 0232; 38 after tasks 0035 + 0087, 41 after 0085 + 0077, 45 after 0058 + 0099, 52 after 0106 + 0079, 55 after 0109, 59 after 0082
    assert [s.number for s in tour.STOPS] == list(range(1, len(tour.STOPS) + 1))
    for s in tour.STOPS:
        assert s.group in tour.GROUPS, s.id
        assert s.set in tour.SETS, s.id
        assert s.title and len(s.title) <= 32, s.id                       # fits the side panel
        assert len(s.see) >= 40 and s.see.rstrip().endswith((".", ")")), s.id
        assert s.where, f"{s.id}: say where in the side panel the function is"
        assert s.check is not None, f"{s.id}: every stop has a number check"
        assert s.auto in ("still", "clip", "") or callable(s.auto), s.id
        assert not s.animation or s.at >= 0 or s.id in tour.OWN_TIME, s.id
    # the groups come in order, each with stops
    groups = [s.group for s in tour.STOPS]
    assert groups == sorted(groups, key=tour.GROUPS.index)
    assert set(groups) == set(tour.GROUPS)
    for ts in tour.SETS.values():
        assert ts.models or ts.id in ("liquid_lab", "multi_lift", "deck_cranes", "test_drive", "winch_sea", "multi_sea", "trailers", "vehicle_cab", "transporters", "carried", "big_ships", "road_vehicles", "rail_drive", "crane_arrival", "foundation", "truck_crane"), ts.id   # (0347: own rigs; 0613a, 0858b: cranes placed; 0916a; 0858d, 0884c, 0889c, 0858f, 0836g, 0847f, 0886, 0890f)
        assert all(packed.isfile(m) for m in ts.models), ts.id
        # the title names its project file: nothing Windows (or GitHub's artifacts) refuses in a file name
        assert not set(ts.title) & set(':\\/*?"<>|'), ts.title
        assert any(s.set == ts.id for s in tour.STOPS), f"set {ts.id} has no stop"
    # the owner's open list (brief): each has its stop
    for sid in ("materials", "cut_look", "decals", "faces", "looks", "joint", "stack", "cylinder", "mechanism",
                "waycover", "copies", "update", "gcode", "tools", "hand", "atc", "chips", "air", "still", "turntable",
                "finishing", "labels", "queue", "shapes"):
        assert tour.find(sid) is not None, sid


def test_marks_toggle_and_notes_are_kept(tmp_path):
    folder = str(tmp_path / "Test tour é")
    tour.mark(folder, "9.9.9", "joint", state=tour.OK_STATE)
    tour.mark(folder, "9.9.9", "cylinder", state=tour.PROBLEM)
    tour.mark(folder, "9.9.9", "cylinder", note="  the rod\n jumps at 2 s ")
    data = tour.load_results(folder, "9.9.9")
    assert data["stops"]["joint"]["state"] == "OK"
    assert data["stops"]["cylinder"] == {"state": "PROBLEM", "note": "the rod jumps at 2 s"}
    tour.mark(folder, "9.9.9", "joint", state=tour.OK_STATE)            # a second click takes it off
    assert tour.load_results(folder, "9.9.9")["stops"]["joint"]["state"] == ""
    # a damaged file starts empty, it does not stop the panel
    with open(tour.results_path(folder, "9.9.9"), "w") as fh:
        fh.write("{nonsense")
    assert tour.load_results(folder, "9.9.9")["stops"] == {}


def test_results_text_has_every_stop_with_its_mark_and_note():
    data = {"stops": {"joint": {"state": "OK", "note": ""}, "cylinder": {"state": "PROBLEM", "note": "rod jumps"}}}
    text = tour.results_text("0.2.99", data, pc="Test CPU, 4 cores, 16 GB; GPU (OPTIX): RTX")
    lines = text.splitlines()
    assert lines[0].startswith("Fresing Render Learning hub 0.2.99 - ")
    assert lines[1] == "PC: Test CPU, 4 cores, 16 GB; GPU (OPTIX): RTX"
    assert lines[2] == f"1 OK, 1 problem, {len(tour.STOPS) - 2} not looked at, of {len(tour.STOPS)} stops"
    j, c = tour.find("joint"), tour.find("cylinder")
    assert f"{j.number:2d}. [OK] {j.title} (joint)" in lines
    assert f"{c.number:2d}. [PROBLEM] {c.title} (cylinder) - rod jumps" in lines
    assert len(lines) == 3 + len(tour.STOPS)


def test_tour_is_a_pc_check_mode_with_its_own_lines_and_report():
    from fresing_render.pccheck import tour as auto
    assert "tour" in core.MODES and core.MODE_TITLES["tour"] == "Learning hub"
    assert core.parse_args(["tour"])["mode"] == "tour"
    lines = auto.lines()
    assert lines[0].id == "tour.build" and len(lines) == len(tour.STOPS) + 1
    assert all(ln.modes == ("tour",) and ln.requires == ("tour.build",) for ln in lines[1:])
    assert lines[1].what == tour.STOPS[0].see
    run = core.Run("0.2.99", "tour", "2026-11-09 10:00", pc={"cpu": "x"})
    run.results = [core.Result("tour.joint", "7. Joint", "0.2.47", status=core.OK, what="The boom turns", note="n",
                               pictures=[core.Picture("joint", "frames", thumb_png=b"\x89PNG")])]
    run.finished = True
    page = core.html_report(run, "block")
    assert "<title>Fresing Render Learning hub</title>" in page and "You should see:</b> The boom turns" in page
    assert "class='card stop'" in page and "data:image/png;base64," in page


def test_documents_and_names(tmp_path):
    assert tour.default_folder().endswith(os.path.join("Fresing Render", "Learning hub"))
    f = str(tmp_path)
    assert tour.hub_path(f, "0.2.99") == os.path.join(f, "Learning hub 0.2.99.blend")
    assert tour.set_path(f, "0.2.99", "mill") == os.path.join(f, "Learning hub 0.2.99 files", "Milling a slot.blend")
    assert tour.set_path(f, "0.2.99", tour.HUB_SET) == tour.hub_path(f, "0.2.99")


def test_claude_md_has_the_tour_rule():
    with open(os.path.join(ROOT, "CLAUDE.md"), encoding="utf-8") as fh:
        text = fh.read()
    assert "Test tour stop" in text and "blender/tour.py" in text


# ---------------------------------------------------------------------------
# in Blender: build, Go for every stop, the buttons, the automatic run for a few stops
# ---------------------------------------------------------------------------

# Task 0583c: the tour's sets are made when a test first needs one (``Built.need``), not all 65 before the first test
# (4–5 min on GitHub): each test then costs about its own sets, and a shard plugin can put the tests in different jobs.
# The whole build is still checked – in PARTS pieces, each building its own sets (``Built.build``).
PARTS = 10         # the files test_tour_go_1.py … _10.py: each makes its sets and runs their stops


class Built:
    """The module's tour folder; unpacks as (bpy, folder, out) like the old fixture. ``out`` holds the sets made so far."""

    def __init__(self, bpy, folder):
        self.bpy, self.folder = bpy, folder
        self.out = {"hub": tour.hub_path(folder, "9.9.9"), "files": {}, "seconds": {}, "errors": {}}

    def __iter__(self):
        return iter((self.bpy, self.folder, self.out))

    def build(self, *set_ids, progress=None):
        """Make these sets now (again, when made before); returns build_all's answer for them."""
        def boundary(*args):
            # Vehicle helpers otherwise exit after 30 idle seconds. own_cpu sees their entire
            # cost when they exit, which can charge a later set for building the vehicles.
            from fresing_render.blender import vehicle_ahead
            vehicle_ahead.close()
            progress(*args)

        got = tour.build_all(self.folder, "9.9.9", only=tuple(set_ids), progress=boundary if progress else None)
        for key in ("files", "seconds", "errors"):
            self.out[key].update(got[key])
        return got

    def need(self, *set_ids):
        missing = [k for k in set_ids if k not in self.out["files"] and k not in self.out["errors"]]
        if missing:
            self.build(*missing)
        assert not [k for k in set_ids if k in self.out["errors"]], {k: self.out["errors"][k] for k in set_ids
                                                                     if k in self.out["errors"]}


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    bpy = pytest.importorskip("bpy")
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    folder = str(tmp_path_factory.mktemp("tour") / "Test tour é")
    b = Built(bpy, folder)
    plain = tour.open_set

    def open_set(f, version, set_id):              # (also what Go and the tour's buttons call)
        if f == folder and version == "9.9.9":
            b.need(set_id)
        return plain(f, version, set_id)
    tour.open_set = open_set
    yield b
    tour.open_set = plain
    fresing_render.unregister()


# Planning weights and the existing aggregate budget only. Individual checks use GitHub history.
SET_SECONDS = json.load(open(os.path.join(os.path.dirname(__file__), "data", "tour_set_seconds.json"), encoding="utf-8"))


def _times(sets):
    """Keep the original weights. Use green samples for additions once available."""
    history = ci_slow.read()
    known = dict(SET_SECONDS)
    for key in tour.SETS.keys() - known.keys():
        runs = history.get(f"tour_set.{key}")
        if runs:
            known[key] = median(runs.values())
    middle = median(known.values()) if known else 1.0
    return {k: known.get(k, middle) for k in sets}, sorted(set(sets) - known.keys())


# The sets that cost most in their stops' checks: they are dealt first, so the pieces come out about even.
HEAVY = {"liquid4": 120, "lifting": 100, "liquid5": 95, "multi_lift": 60}


def part_sets(part: int) -> list:
    """The sets of piece ``part`` (0 … PARTS - 1): the longest first into the piece with the least so far."""
    seconds, _ = _times(tour.SETS)
    weight = {k: HEAVY.get(k, 0) + seconds[k] + 2 * sum(st.set == k for st in tour.STOPS)
              for k in tour.SETS}
    load, got = [0.0] * PARTS, [[] for _ in range(PARTS)]
    for k in sorted(tour.SETS, key=lambda k: (-weight[k], k)):
        i = min(range(PARTS), key=lambda i: (load[i], i))
        load[i] += weight[k]
        got[i].append(k)
    return [k for k in tour.SETS if k in got[part]]


def test_the_pieces_take_every_set():
    assert sorted(k for i in range(PARTS) for k in part_sets(i)) == sorted(tour.SETS)
    files = glob.glob(os.path.join(os.path.dirname(__file__), "test_tour_go_*.py"))
    assert len(files) == PARTS, sorted(files)


def _box(recorded):
    """The tour's original aggregate allowance per piece (0792, 0877a)."""
    return max(1.25 * recorded, recorded + 55.0)


def check_build(built, sets, record_property):
    seconds, missing = _times(sets)
    if missing:
        record_property("tour_estimates", f"Tour sets without a time, planned at {seconds[missing[0]]:g} s each – "
                        + ", ".join(missing))
    # build_all reports progress at each set's start and once at the end. Its files are in build
    # order (hub last). Charge this thread and the STEP readers it waited for, never the wait for a core.
    marks = []
    out = built.build(*sets, progress=lambda *_: marks.append(steady.own_cpu()))
    assert out["errors"] == {}
    assert set(out["files"]) == set(sets)
    if tour.HUB_SET in sets:
        assert out["hub"] == tour.hub_path(built.folder, "9.9.9") and os.path.isfile(out["hub"])
    assert len(marks) == len(sets) + 1
    yard = steady.yard()
    samples = {f"tour_set.{key}": round(steady.scaled(marks[i + 1] - marks[i], yard), 6)
               for i, key in enumerate(out["files"])}
    record_property("tour_set_cpu", json.dumps(samples))
    _, failures = ci_slow.compare(samples)
    # A first observation cannot fail an otherwise healthy piece. Keep the aggregate check for known sets.
    measured = [k for k in sets if k not in missing]
    total = sum(samples[f"tour_set.{k}"] for k in measured)
    limit = _box(sum(seconds[k] for k in measured))
    if total >= limit:
        failures.append(f"Tour builds took {total:.1f} scaled CPU s, aggregate limit {limit:.1f} s")
    assert not failures, "\n".join(failures)


def test_the_recorded_seconds_name_real_sets():
    assert [k for k in SET_SECONDS if k not in tour.SETS] == []
    assert all(0 < v < 60 for v in SET_SECONDS.values()), "a set of a minute: make it lighter (every run builds it)"


def test_missing_set_seconds_are_named(monkeypatch):
    monkeypatch.delitem(SET_SECONDS, "looks")
    monkeypatch.setattr(ci_slow, "read", lambda: {})
    assert _times(["looks"]) == ({"looks": median(SET_SECONDS.values())}, ["looks"])
    assert sum("looks" in part_sets(i) for i in range(PARTS)) == 1
    monkeypatch.setattr(ci_slow, "read", lambda: {"tour_set.looks": {"7": 13}})
    assert _times(["looks"]) == ({"looks": 13}, [])


def test_vehicle_helpers_are_charged_to_the_set_that_started_them(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from fresing_render import blender

    pending = []
    paid = []

    def close():
        paid.extend(pending)
        pending.clear()

    def build(folder, version, only, progress):
        progress(0, 2, "Vehicles")
        pending.append(12)
        progress(1, 2, "Ground")
        progress(2, 2, "")
        return {"files": {}, "seconds": {}, "errors": {}}

    monkeypatch.setattr(blender, "vehicle_ahead", SimpleNamespace(close=close), raising=False)
    monkeypatch.setattr(tour, "build_all", build)
    marks = []
    Built(None, str(tmp_path)).build("road_vehicles", "outdoor", progress=lambda *_: marks.append(sum(paid)))
    assert marks == [0, 12, 12]


def test_build_uses_green_runs_and_keeps_the_aggregate_limit(monkeypatch):
    class Build:
        def build(self, *keys, progress):
            for i in range(len(keys) + 1):
                progress(i, len(keys), "")
            return {"errors": {}, "files": dict.fromkeys(keys), "seconds": dict.fromkeys(keys, 9999)}

    monkeypatch.setitem(SET_SECONDS, "free_way", 3)
    monkeypatch.setattr(steady, "yard", lambda: steady.Y_REF)
    ticks = iter([0, 6.7, 0, 9, 0, 9.01, 0, 58, 0, 999])
    monkeypatch.setattr(steady, "own_cpu", lambda: next(ticks))
    history, props = {}, {}
    monkeypatch.setattr(ci_slow, "read", lambda: history)
    check_build(Build(), ["free_way"], props.__setitem__)
    assert json.loads(props["tour_set_cpu"]) == {"tour_set.free_way": 6.7}
    history["tour_set.free_way"] = dict(enumerate([1, 2, 3, 5, 40]))
    check_build(Build(), ["free_way"], props.__setitem__)
    with pytest.raises(AssertionError, match="free_way"):
        check_build(Build(), ["free_way"], props.__setitem__)
    history.clear()
    with pytest.raises(AssertionError, match="aggregate limit"):
        check_build(Build(), ["free_way"], props.__setitem__)
    check_build(Build(), ["new_set"], props.__setitem__)
    assert "new_set" in props["tour_estimates"]
    assert json.loads(props["tour_set_cpu"]) == {"tour_set.new_set": 999}


def check_go(built, stop_id):
    bpy, folder, _out = built
    st = tour.find(stop_id)
    tour.open_set(folder, "9.9.9", st.set)
    sc = bpy.context.scene
    assert sc[tour.TAG] == st.set and tour.tour_of_file(sc) == (folder, "9.9.9")
    assert tour.apply(st, sc) == []
    s = sc.fresing
    if st.animation:
        assert s.anim_baked == st.animation and s.animations[s.animations_index].name == st.animation
        assert sc.frame_current == tour.frame_for(sc, st)
    else:
        assert s.active_shot == tour.shot_name(st) and sc.frame_current == sc.frame_start
    if st.select:
        assert bpy.context.view_layer.objects.active is not None
        assert bpy.context.view_layer.objects.active.get("fr_name") in st.select
    assert sc.camera is not None
    _only_its_models(sc, st)
    assert st.check(sc)


def _only_its_models(sc, st):
    """Task 0773: in a project of several models a stop names what it shows; Go hides the others in the view only."""
    from fresing_render.blender import build
    roots = build.model_roots(sc)
    if len(roots) < 2:
        return
    assert st.models, f"'{st.id}': its set has {len(roots)} models – name the one(s) it shows (models=…, or ALL)"
    if tuple(st.models) == tour.ALL:
        assert not any(tour.TOUR_HIDE in o for o in sc.objects)
        return
    keep, missing = tour.stop_roots(sc, st)
    assert keep and not missing, (st.id, missing)
    others = [r for r in roots if r not in keep]
    hidden = [o for o in tour.objects_of_models(sc, others) if o.type == "MESH"]
    assert hidden and not any(o.visible_get() for o in hidden), f"'{st.id}': another model still shows"
    shown = [o for o in tour.objects_of_models(sc, keep) if o.type == "MESH" and o.visible_get()]
    assert shown, f"'{st.id}': its own model does not show"
    s = sc.fresing                                       # a drawn hose / chain / cable goes with the model it is on
    for it in list(s.flex) + list(s.cables):
        if it.part is not None and it.part.get("fr_drawn"):
            assert it.part.visible_get() == (it.part.name in {o.name for o in tour.objects_of_models(sc, keep)}), \
                (st.id, it.name)


def test_a_stop_shows_only_its_model_and_the_others_come_back(built, tmp_path):
    """Task 0773 (owner, stop 77): "A drawn cable route" shows only the A-frame with its wire; the next stop shows
    its own model, a stop about all of them shows all; a save never keeps a model hidden; the automatic run's picture
    leaves the hidden ones out and puts hide_render back."""
    bpy, folder, _out = built
    from fresing_render.blender import build
    tour.open_set(folder, "9.9.9", "flex_drawn")
    sc = bpy.context.scene
    roots = {r.get(tour.MODEL_KEY): r for r in build.model_roots(sc)}
    assert set(roots) == {"hoses", "chains", "cable"}

    def shows(name):
        return any(o.visible_get() for o in tour.objects_of_models(sc, [roots[name]]) if o.type == "MESH")

    assert tour.apply(tour.find("drawn_cable"), sc) == []
    assert shows("cable") and not shows("hoses") and not shows("chains")
    drawn = {it.name: it.part for it in list(sc.fresing.flex) + list(sc.fresing.cables)}
    assert drawn["Drawn rope"].visible_get() and not drawn["Hose 1"].visible_get()       # the drawn ones go along
    assert not drawn["Drag chain 1"].visible_get() and not drawn["Power cable"].visible_get()
    marked = [o.name for o in sc.objects if tour.TOUR_HIDE in o]
    assert marked and all(not bpy.data.objects[n].hide_render for n in marked)
    with tour.render_without_hidden(sc):
        assert all(bpy.data.objects[n].hide_render for n in marked)
    assert all(not bpy.data.objects[n].hide_render for n in marked)
    path = str(tmp_path / "saved.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    assert not shows("hoses") and all(tour.TOUR_HIDE in bpy.data.objects[n] for n in marked)   # hidden again after
    assert tour.apply(tour.find("drawn_chain"), sc) == []
    assert shows("chains") and not shows("cable") and not shows("hoses")
    assert tour.apply(tour.find("drawn_replace"), sc) == []                  # about all three
    assert shows("hoses") and shows("chains") and shows("cable")
    assert not any(tour.TOUR_HIDE in o for o in sc.objects)
    bpy.ops.wm.open_mainfile(filepath=path)                                   # the saved copy: nothing hidden
    sc = bpy.context.scene
    roots = {r.get(tour.MODEL_KEY): r for r in build.model_roots(sc)}
    assert shows("hoses") and shows("chains") and not any(tour.TOUR_HIDE in o for o in sc.objects)


def test_go_mark_note_and_copy_buttons(built, tmp_path):
    bpy, folder, _out = built
    built.need("cylinder")                              # Go below opens it
    tour.open_set(folder, "9.9.9", tour.HUB_SET)
    assert bpy.ops.fresing.tour_go(stop="joint") == {"FINISHED"}
    assert bpy.context.scene.fresing.anim_baked == "Boom up"
    assert bpy.ops.fresing.tour_mark(stop="joint", state="OK") == {"FINISHED"}
    assert bpy.ops.fresing.tour_mark(stop="looks", state="PROBLEM") == {"FINISHED"}
    assert bpy.ops.fresing.tour_note("EXEC_DEFAULT", stop="looks", note="rim too bright") == {"FINISHED"}
    assert bpy.ops.fresing.tour_pick(stop="looks") == {"FINISHED"}
    data = tour.load_results(folder, "9.9.9")
    assert data["current"] == "looks" and data["stops"]["looks"] == {"state": "PROBLEM", "note": "rim too bright"}
    assert bpy.ops.fresing.tour_copy() == {"FINISHED"}
    with open(tour.results_txt_path(folder, "9.9.9"), encoding="utf-8") as fh:
        text = fh.read()
    looks = tour.find("looks")
    assert f"[PROBLEM] {looks.title} (looks) - rim too bright" in text and "[OK] Joint: the boom turns" in text
    # Go to a stop of another project opens it (in the app the stop is then set up after loading)
    assert bpy.ops.fresing.tour_go(stop="cylinder") == {"FINISHED"}
    assert bpy.context.scene[tour.TAG] == "cylinder"
    assert tour.load_results(folder, "9.9.9")["current"] == "cylinder"
    from fresing_render.blender import ops_tour
    ops_tour._PENDING.clear()


def test_the_panel_shows_only_in_a_tour_project(built):
    bpy, folder, _out = built
    from fresing_render.blender import ui_tour
    tour.open_set(folder, "9.9.9", "faces")
    assert ui_tour.FRESING_PT_tour.poll(bpy.context)
    bpy.ops.wm.read_homefile(use_empty=True)
    assert not ui_tour.FRESING_PT_tour.poll(bpy.context)


def test_automatic_run_renders_a_picture_per_stop(built, tmp_path, monkeypatch):
    bpy, _folder, _out = built
    from fresing_render.pccheck import runner
    monkeypatch.setenv("FRESING_PCCHECK_DIR", str(tmp_path / "hist"))
    monkeypatch.setenv("FRESING_SELFTEST_NO_GPU", "1")
    monkeypatch.setenv("FRESING_PCCHECK_ONLY", "tour.build,tour.faces,tour.cylinder,tour.queue,tour.shapes")
    # Task 0583c: the run's own "Make the Learning hub" line makes only the sets of the stops it runs (and the hub);
    # that every set builds is test_the_tour_builds_every_project's, with the same build_all.
    plain = tour.build_all
    sets = {tour.HUB_SET} | {tour.find(i).set for i in ("faces", "cylinder", "queue", "shapes")}
    monkeypatch.setattr(tour, "build_all", lambda folder, version="", only=(), progress=None:
                        plain(folder, version, only=tuple(k for k in (only or tour.SETS) if k in sets),
                              progress=progress))
    desk = tmp_path / "Desktop"
    desk.mkdir()
    run = runner.run("tour", str(desk), open_report=False)
    by = {r.id: r for r in run.results}
    assert [r.id for r in run.results] == ["tour.build", "tour.faces", "tour.cylinder", "tour.queue", "tour.shapes"]
    assert all(r.status == core.OK for r in run.results), [(r.id, r.reason) for r in run.results]
    assert len(by["tour.faces"].pictures) == 1 and len(by["tour.shapes"].pictures) == 2
    assert by["tour.cylinder"].pictures[0].width > core.THUMB_WIDTH          # three frames side by side
    assert "MP4" in by["tour.queue"].note                                     # small frames: job["scale"] (queue.py)
    page = (desk / runner.TOUR_REPORT_NAME).read_text(encoding="utf-8")
    assert "Fresing Render Learning hub" in page and page.count("class='card stop'") == 5
    block = (tmp_path / "hist" / "last_run.txt").read_text(encoding="utf-8")
    assert block.startswith("Fresing Render PC check") and "Learning hub" in block.splitlines()[0]


def test_three_tools_cuts_nothing_outside_the_program(built):
    """Task 0096: after the manual changes at Z10 the end mill (27.7 mm longer than the face mill) dove 17.7 mm into
    the block at X20 Y0. The milled block now has nothing cut deeper than the end mill's slot (Z-6), and at X20 Y0
    (the face mill's strip) nothing deeper than its 1 mm."""
    import manifold3d as mf
    import numpy as np

    from fresing_render.blender import animation, machining
    from fresing_render.core import machining as mcore
    bpy, folder, _out = built
    tour.open_set(folder, "9.9.9", "tools")
    sc = bpy.context.scene
    a = sc.fresing.animations["Three tools"]
    r = animation.bake(sc, a)
    assert not [w for w in r["warnings"] if "G43" in w], r["warnings"]
    wp = machining.workpiece(sc)
    assert wp is not None and machining.is_active(sc)

    def solid():
        me = wp.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        me.calc_loop_triangles()
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        t = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", t)
        mw = np.array(wp.matrix_world)
        zero = np.array(sc.fresing.cnc.zero_empty.matrix_world.inverted())
        m = zero @ mw                                 # the block in the program's coordinates (m)
        pts = v.reshape(-1, 3).astype(float) @ m[:3, :3].T + m[:3, 3]
        return mcore.solid_from_mesh(pts * 1000.0, t.reshape(-1, 3))      # mm

    sc.frame_set(sc.frame_start)
    machining.sample(sc)
    sc.frame_set(sc.frame_start)
    before = solid()
    sc.frame_set(sc.frame_end)
    after = solid()
    gone = before - after
    assert gone.volume() > 1000.0                     # it did cut (mm³)
    lo = np.array(gone.bounding_box()[:3])
    assert lo[2] >= -6.05, lo                         # the end mill's slot is the deepest cut
    probe = mf.Manifold.cube((6.0, 6.0, 30.0)).translate((17.0, -3.0, -31.05))   # X17..23 Y-3..3, below Z-1.05
    assert (gone ^ probe).volume() < 1e-3


def test_one_chapter_open_at_a_time(built):
    """Task 0281: opening a chapter closes the other; a pick in another chapter opens that one only."""
    bpy, folder, _out = built
    from fresing_render.blender import ui_tour
    tour.open_set(folder, "9.9.9", tour.HUB_SET)
    first = tour.STOPS[0]
    other = next(g for g in tour.GROUPS if g != first.group)
    assert bpy.ops.fresing.tour_pick(stop=first.id) == {"FINISHED"}
    assert ui_tour.open_chapter(first.group) == first.group
    assert bpy.ops.fresing.tour_chapter(group=other) == {"FINISHED"}
    assert ui_tour.open_chapter(first.group) == other          # only one open
    assert bpy.ops.fresing.tour_chapter(group=other) == {"FINISHED"}
    assert ui_tour.open_chapter(first.group) == ""             # clicking the open one closes it
    second = next(s for s in tour.STOPS if s.group == other)
    assert ui_tour.open_chapter(second.group) == other         # a pick in another chapter opens that one
    assert ui_tour.open_chapter(first.group) == first.group


def test_lesson_buttons_come_before_the_step_text():
    import inspect
    from fresing_render.blender import ui_lesson
    src = inspect.getsource(ui_lesson)          # the class's draw may be wrapped by panels.install
    src = src[src.index("class FRESING_PT_lesson"):src.index("class FRESING_OT_lesson_next")]
    assert src.index("lesson_back") < src.index("lesson_play_on") < src.index("st.say")


# ---------------------------------------------------------------------------
# task 0450: the Learning hub's crane is a clean customer project (B2 rows 6, 7, 16, 17; B4 row 5; B6 row 1)
# ---------------------------------------------------------------------------

def test_the_crane_opens_clean_for_a_customer(built):
    bpy, folder, _out = built
    built.need(tour.HUB_SET)
    bpy.ops.wm.open_mainfile(filepath=tour.set_path(folder, "9.9.9", tour.HUB_SET))   # as saved, not as an earlier Go left it
    s = bpy.context.scene.fresing
    assert len(s.queue) == 0, "row 6: the queue holds jobs before anyone asked"            # was 2 jobs
    assert s.brand_contact == "", "row 17: a placeholder address on the end card"           # was www.example.com
    names = [ob.name for ob in bpy.context.scene.objects if ob.get("fr_camera")]
    assert names and not [n for n in names if n.startswith("Tour")], f"row 16: {names}"
    assert {"Three-quarter view", "Exploded", "Soft background", "Upright"} <= set(names)


def test_the_brochure_stop_shows_the_whole_crane_after_a_stop_that_selects(built):
    """The brochure picture frames what is selected (task 1000c), and the stop before may leave a part selected (task 0879b)."""
    check_go(built, "joint")
    check_go(built, "brochure")


def test_the_queue_stop_adds_its_jobs_at_go(built):
    bpy, folder, _out = built
    built.need(tour.HUB_SET)
    bpy.ops.wm.open_mainfile(filepath=tour.set_path(folder, "9.9.9", tour.HUB_SET))
    sc = bpy.context.scene
    assert len(sc.fresing.queue) == 0
    st = tour.find("queue")
    assert tour.apply(st, sc) == []
    assert sorted(j.kind for j in sc.fresing.queue) == ["ANIMATION", "STILL"]
    tour.apply(st, sc)                                   # a second Go adds nothing
    assert len(sc.fresing.queue) == 2
    for i in reversed(range(len(sc.fresing.queue))):
        sc.fresing.queue.remove(i)


def check_no_absolute_output(built, set_id):              # row 7 + B4 row 5: every set (task 0583c: one test each)
    bpy, folder, out = built
    tour.open_set(folder, "9.9.9", set_id)
    assert bpy.context.scene.fresing.out_folder == "", set_id


def test_a_hub_project_saved_elsewhere_keeps_the_hub_folder(built, tmp_path):
    """B6 row 1: Save As to Documents must not make that folder the tour folder."""
    bpy, folder, _out = built
    tour.open_set(folder, "9.9.9", tour.HUB_SET)
    sc = bpy.context.scene
    assert tour.tour_of_file(sc) == (folder, "9.9.9")
    elsewhere = tmp_path / "Documents é"
    elsewhere.mkdir()
    bpy.ops.wm.save_as_mainfile(filepath=str(elsewhere / "My crane.blend"), copy=False)
    try:
        got, version = tour.tour_of_file(bpy.context.scene)
        assert version == "9.9.9" and os.path.normpath(got) != os.path.normpath(str(elsewhere))
        assert os.path.normpath(got) == os.path.normpath(tour.default_folder())
    finally:
        tour.open_set(folder, "9.9.9", tour.HUB_SET)


def test_a_learning_project_saved_under_its_own_name_gets_that_name(built, tmp_path):
    """Task 0499 (B7 row 5): cameras and saved scenes say the project's name, it is no hub project any more, the
    Save As box proposes its title in Documents; inside the hub nothing is renamed."""
    bpy, folder, _out = built
    st = tour.find("lift_plan") or next(x for x in tour.STOPS if x.set == "lifting")
    tour.open_set(folder, "9.9.9", st.set)
    sc = bpy.context.scene
    names = [o.name for o in sc.objects if o.get("fr_camera")]
    assert any(n.startswith("Tour") for n in names), names
    assert tour.save_as_defaults(sc) == (tour.SETS[st.set].title, tour.documents_dir())
    assert tour.hub_file(sc)
    own = tmp_path / "Documents é"
    own.mkdir()
    res = bpy.ops.fresing.save_as(name="My lift", folder=str(own))
    assert res == {"FINISHED"}
    sc = bpy.context.scene
    assert not tour.is_tour(sc) and sc.get(tour.TAG_OWN) == "My lift"
    assert not [o.name for o in sc.objects if o.get("fr_camera") and o.name.startswith("Tour")]
    assert sum(o.name.startswith("My lift") for o in sc.objects if o.get("fr_camera")) == sum(n.startswith("Tour") for n in names)
    assert not [x.name for x in sc.fresing.shots if x.name.startswith("Tour")]
    assert all(not a.start_shot.startswith("Tour") for a in sc.fresing.animations)
    assert tour.tour_of_file(sc) == ("", "")
    tour.open_set(folder, "9.9.9", st.set)         # (the hub project is untouched)
    assert tour.is_tour(bpy.context.scene)
    assert any(o.name.startswith("Tour") for o in bpy.context.scene.objects if o.get("fr_camera"))


def test_go_on_the_tool_changer_starts_at_the_first_change_and_the_toolpath_is_hidden(built):
    """Task 0499 (B9 rows 11, 12): stop atc shows the first change (not frame 1); the toolpath stop hides the lines."""
    bpy, folder, _out = built
    st = tour.find("atc")
    tour.open_set(folder, "9.9.9", st.set)
    sc = bpy.context.scene
    assert tour.apply(st, sc) == []
    assert sc.frame_current > 10, sc.frame_current
    st = tour.find("toolpath")
    tour.open_set(folder, "9.9.9", st.set)
    sc = bpy.context.scene
    assert tour.apply(st, sc) == []
    _a, blk = tour._toolpath_step(sc)
    assert blk.gcode_path is False


def test_a_liquid_check_shows_only_its_own_rig(built):
    """Task 0499 (B9 row 22): Go on a check of the liquid lab hides the other rigs."""
    bpy, folder, _out = built
    tour.open_set(folder, "9.9.9", "liquid_lab")
    sc = bpy.context.scene
    assert tour.apply(tour.find("liquid_slot"), sc) == []
    shown = {o.name.split(" ")[4] for o in sc.objects if o.get("fr_liquid_lab") == "rig" and not o.hide_viewport}
    assert shown == {"slot"}, shown
    assert tour.apply(tour.find("liquid_tilt"), sc) == []
    shown = {o.name.split(" ")[4] for o in sc.objects if o.get("fr_liquid_lab") == "rig" and not o.hide_viewport}
    assert shown == {"tilt"}, shown


def test_open_it_now_after_a_make_from_help_opens_the_testers_face(monkeypatch):
    """Task 0499 (B8 row 2): the card's Open it now passes test=True when the hub was made for a tester; task 0521
    (P7): the make carries it as its own setting (no clock), Try again keeps it."""
    from fresing_render.blender import hub_progress as hp
    got = []
    monkeypatch.setattr(hp, "_open_hub_later", lambda path, test=False: got.append((path, test)))
    monkeypatch.setattr(hp, "dismiss", lambda: None)
    monkeypatch.setattr(hp, "redraw", lambda: None)
    for test in (True, False):
        hp.STATE.update(mode="ready", hub="/x/hub.blend", test=test)
        hp.press("open")
    assert got == [("/x/hub.blend", True), ("/x/hub.blend", False)]
    made = []
    from types import SimpleNamespace
    monkeypatch.setattr(hp, "bpy", SimpleNamespace(ops=SimpleNamespace(fresing=SimpleNamespace(
        tour_make=lambda *a, **kw: made.append(kw) or {"FINISHED"}))), raising=False)
    hp.STATE.update(mode="failed", folder="/x", only="", test=True)
    hp.press("again")
    assert made and made[0]["test"] is True


def test_the_testers_entry_opens_the_testers_face(monkeypatch, tmp_path):
    """Task 0521 (P7): Help has one entry of its own, "Test the app – OK / Problem…": it opens a made hub with
    test=True, else makes it with test=True; the learner's entry (Open the Learning hub) never does."""
    from types import SimpleNamespace

    from fresing_render.blender import ops_tour, tour
    calls = []
    fake_ops = SimpleNamespace(fresing=SimpleNamespace(
        tour_open=lambda how, **kw: calls.append(("open", kw)) or {"FINISHED"},
        tour_make=lambda how, **kw: calls.append(("make", kw)) or {"FINISHED"}))
    monkeypatch.setattr(ops_tour.bpy, "ops", fake_ops)
    monkeypatch.setattr(ops_tour, "building", lambda: {})
    monkeypatch.setattr(tour, "default_folder", lambda: str(tmp_path))
    op = SimpleNamespace(report=lambda *a: None)
    ops_tour.FRESING_OT_tour_test._go(op, None, "EXEC_DEFAULT")
    assert calls == [("make", {"test": True})]
    calls.clear()
    monkeypatch.setattr(tour, "ready_path", lambda f, v: "/x/hub.blend")
    monkeypatch.setattr(tour, "made_sets", lambda f, v: list(tour.SETS))
    ops_tour.FRESING_OT_tour_test._go(op, None, "EXEC_DEFAULT")
    assert calls == [("open", {"filepath": "/x/hub.blend", "test": True})]
    calls.clear()
    ops_tour.FRESING_OT_tour_take.execute(op, None)
    assert calls == [("open", {"filepath": "/x/hub.blend"})]
    rows = []
    ops_tour.draw_help(SimpleNamespace(operator=lambda idname, **kw: rows.append((idname, kw.get("text"))),
                                       label=lambda **kw: rows.append(("label", kw.get("text")))))
    assert rows == [("fresing.tour_test", "Test the app – OK / Problem…")]


# task 0521: the Learning hub – one name, the tester's way in, stops that show what they say
# ---------------------------------------------------------------------------

def test_go_turns_live_preview_on_only_where_the_look_needs_it():
    """T1: on at a look stop, back to solid at the next stop that does not need it – but only when Go turned it on."""
    assert tour.live_now(False, True, False) == (True, True)          # solid -> a look stop: on, Go's own
    assert tour.live_now(True, True, True) == (True, True)            # still on, still Go's
    assert tour.live_now(True, False, True) == (False, False)         # Go's own: back to solid
    assert tour.live_now(True, True, False) == (True, False)          # the user's own Live preview: kept, not Go's
    assert tour.live_now(True, False, False) == (True, False)         # ... and never switched off by Go
    assert tour.live_now(False, False, False) == (False, False)
    live = {s.id for s in tour.STOPS if s.live}
    assert live == set(tour.LIVE_STOPS) and len(live) >= 20
    assert {"weather", "marine", "materials", "decals", "sea_cable"} <= live
    assert not live & {"joint", "web3d", "lifting_zones"}


def test_the_stops_that_say_go_saves_make_their_file():
    """T2: the web 3D stops are made by Go; their text says Go saves, never "this stop saves"."""
    makes = [s for s in tour.STOPS if s.makes]
    assert {s.id for s in makes} == {"web3d", "web3d_env", "web3d_light"}
    for s in makes:
        assert s.see.startswith("Go saves") and s.check is not None
    assert not any("This stop saves" in s.see for s in tour.STOPS)


def test_one_name_the_user_reads():
    """P6: Learning hub everywhere the user reads – the stops' texts, the panel, the buttons."""
    import inspect
    import re

    from fresing_render.blender import ops_tour, ui_tour, welcome
    for s in tour.STOPS:
        words = re.findall(r"\b(?:test tour|TEST TOUR|the tour's|this tour|next to the tour)\b", s.see + s.where)
        assert not words, (s.id, words)
    src = inspect.getsource(ui_tour) + inspect.getsource(ops_tour.FRESING_OT_tour_copy)
    assert "Make the tour" not in src and "whole tour" not in src and "lead chat" not in src
    assert "new test model" not in inspect.getsource(welcome)
    assert tour.NAME == "Learning hub" and tour.default_folder().endswith("Learning hub")


def test_find_a_stop_by_number(built):
    """T4: Find stop no. picks the stop with that number; picking or Go shows its number there."""
    bpy, folder, _out = built
    from fresing_render.blender import ops_tour
    tour.open_set(folder, "9.9.9", tour.HUB_SET)
    wm = bpy.context.window_manager
    st = tour.find("explode")
    setattr(wm, ops_tour.FIND, st.number)
    assert tour.load_results(folder, "9.9.9")["current"] == "explode"
    assert bpy.ops.fresing.tour_pick(stop="joint") == {"FINISHED"}
    assert getattr(wm, ops_tour.FIND) == tour.find("joint").number
    assert tour.load_results(folder, "9.9.9")["current"] == "joint"


def test_the_buttons_stay_in_one_place():
    """T4 (B8 row 12): Go and Next – for a tester OK / Problem / Note… – are drawn in one box ABOVE the list."""
    from types import SimpleNamespace

    from fresing_render.blender import ui_tour

    class Lay:
        def __init__(self, log):
            self.log = log
            self.scale_y, self.enabled, self.alignment = 1.0, True, ""

        def box(self, *a, **kw):
            return self

        row = column = box

        def operator(self, idname, text="", **kw):
            self.log.append((idname, text))
            return SimpleNamespace()

    log = []
    st = tour.find("joint")
    ui_tour.controls(Lay(log), None, st, "", "", testing=True)
    assert [i for i, _t in log] == ["fresing.tour_go", "fresing.tour_go", "fresing.tour_mark", "fresing.tour_mark",
                                    "fresing.tour_note"]
    assert log[1][1] == f"Next: {st.number + 1}"
    log.clear()
    ui_tour.controls(Lay(log), None, st, "", "", testing=False)
    assert [i for i, _t in log] == ["fresing.tour_go", "fresing.tour_go"]     # a learner: no OK / Problem


class _Rows:
    """A stand-in layout that counts the drawn rows: a label, button or field takes a row of its column, one row
    of a row() holds all of them (task 0917)."""

    def __init__(self, rows, row=None):
        self.rows, self.one = rows, row
        self.scale_y, self.enabled, self.alignment, self.active, self.alert = 1.0, True, "", True, False

    def column(self, *a, **kw):
        return _Rows(self.rows, self.one)

    box = column

    def row(self, *a, **kw):
        if self.one is None:
            self.rows.append([])
        return _Rows(self.rows, self.one if self.one is not None else len(self.rows) - 1)

    def _add(self, what):
        if self.one is None:
            self.rows.append([what])
        else:
            self.rows[self.one].append(what)
        return type("Op", (), {})()

    def label(self, text="", **kw):
        self._add(text)

    def operator(self, idname, text="", **kw):
        return self._add(f"<{idname}> {text}")

    def prop(self, data, name, text="", **kw):
        self._add(text)

    def separator(self, *a, **kw):
        pass


@pytest.mark.parametrize("testing", [False, True])
@pytest.mark.parametrize("missing", [False, True])
def test_go_and_next_stay_in_sight_after_a_big_update(monkeypatch, testing, missing):
    """Task 0917: after a jump of many versions the hub's stops panel listed every new and changed set above Go and
    Next – over 40 lines. At the narrowest panel Go and Next are within the first 12 rows."""
    from types import SimpleNamespace

    from fresing_render.blender import first_setup, ops_tour, ui_tour

    sets = list(tour.SETS)
    made = [k for k in sets if not missing or k != tour.STOPS[-1].set]
    monkeypatch.setattr(tour, "tour_of_file", lambda scene: ("folder", "9.9.9"))
    monkeypatch.setattr(tour, "made_sets", lambda folder, version: made)
    monkeypatch.setattr(tour, "load_results", lambda folder, version: {"stops": {}, "current": tour.STOPS[0].id})
    monkeypatch.setattr(ops_tour, "test_mode", lambda: testing)
    monkeypatch.setattr(first_setup, "suggested_chapter", lambda: "")
    monkeypatch.setattr(ui_tour, "_since", lambda: "0.0.1")        # every set is new to this user
    monkeypatch.setattr(ui_tour.ui, "fold", lambda *a, **kw: None)
    monkeypatch.setattr(ui_tour.ui, "big_row", lambda layout, *a: layout.row())
    context = SimpleNamespace(scene=None, window_manager=SimpleNamespace(), region=SimpleNamespace(width=110),
                              preferences=SimpleNamespace(system=SimpleNamespace(ui_scale=1.0)))
    rows = []
    ui_tour.FRESING_PT_tour.draw(SimpleNamespace(layout=_Rows(rows)), context)
    go = next(i for i, row in enumerate(rows) if any("<fresing.tour_go> Go:" in c for c in row))
    assert any("<fresing.tour_go> Next:" in c for c in rows[go])
    assert go < 12, rows[:go + 1]
    words = " ".join(c for row in rows for c in row)
    assert "New or changed since" not in words
    assert any("\u2013 New" in c for row in rows for c in row)          # the mark behind a stop stays
    n = sum(1 for s in tour.STOPS if s.set not in made)
    said = " ".join(c for row in rows[:go] for c in row)
    assert (f"{n} stops' projects are not made yet." in said or f"{n} stop's project is not made yet." in said) == missing
    assert any("<fresing.tour_make>" in c for row in rows[:go] for c in row) == missing


def test_the_props_stop_sees_every_prop(built):
    """B8 F1 row 15 (stop 27): the camera sees every prop – a ray from the camera to each prop's middle meets that
    prop first (the container and the warehouse racks hid five of them)."""
    bpy, folder, _out = built
    from mathutils import Vector

    from fresing_render.blender import surroundings as sur
    tour.open_set(folder, "9.9.9", "props")
    sc = bpy.context.scene
    assert tour.apply(tour.find("props"), sc) == []
    bpy.context.view_layer.update()
    eye = sc.camera.matrix_world.translation
    dg = bpy.context.evaluated_depsgraph_get()
    hidden = []
    def first_hit(mid):
        start, way = eye.copy(), (mid - eye).normalized()
        for _k in range(6):                       # the hall's shell is cut away towards the camera: look through it
            hit, at, _n, _i, got, _m = sc.ray_cast(dg, start, way, distance=(mid - start).length + 1.0)
            if not (hit and got is not None and got.original.name.endswith(": shell")):
                break
            start = at + way * 1e-3
        return got.original if hit and got is not None else None

    for ob in sur.props(sc):
        lo = Vector(min(c[i] for c in ob.bound_box) for i in range(3))
        hi = Vector(max(c[i] for c in ob.bound_box) for i in range(3))
        aims = [ob.matrix_world @ Vector((lo.x + (hi.x - lo.x) * fx, lo.y + (hi.y - lo.y) * fy, lo.z + (hi.z - lo.z) * fz))
                for fz in (0.5, 0.7, 0.85, 0.3) for fx, fy in ((0.5, 0.5), (0.4, 0.4), (0.6, 0.6))]
        got = [first_hit(m) for m in aims]        # a person's middle can lie between arm and body: a few aims
        if ob not in got:
            hidden.append((ob.name, [g.name if g is not None else None for g in got][:3]))
    assert not hidden, hidden


def test_the_import_again_copies_stand_apart(built):
    """B8 F1 row 15 (stop 29): the two copies do not overlap, and the second is the crane's own stored import."""
    bpy, folder, _out = built
    import numpy as np
    from mathutils import Vector

    from fresing_render.blender import build
    tour.open_set(folder, "9.9.9", "import")
    sc = bpy.context.scene
    assert tour.apply(tour.find("import_again"), sc) == []
    boxes = []
    for r in build.model_roots(sc):
        pts = np.array([tuple(o.matrix_world @ Vector(c)) for o in build.iter_parts(sc) if tour._root_is(o, r)
                        for c in o.bound_box])
        boxes.append((pts.min(0), pts.max(0)))
    (a0, a1), (b0, b1) = boxes
    assert a1[0] < b0[0] or b1[0] < a0[0] or a1[1] < b0[1] or b1[1] < a0[1], boxes
    assert "2 copies of" in tour.find("import_again").check(sc)


def test_each_weld_stop_shows_only_its_own_weldment(built):
    """B8 F1 row 8: the welds stop hides the CAD weldment (its symbols too), the CAD stop the first one."""
    bpy, folder, _out = built
    from fresing_render.blender import weld_symbols, welds
    tour.open_set(folder, "9.9.9", "welds")
    sc = bpy.context.scene
    assert tour.apply(tour.find("welds"), sc) == []
    shown = [it for it in welds.items(sc) if weld_symbols.shown(it)]
    assert len(shown) == len(welds.TEST_WELDS) and not any(it.from_cad for it in shown)
    assert tour.apply(tour.find("welds_cad"), sc) == []
    shown = [it for it in welds.items(sc) if weld_symbols.shown(it)]
    assert len(shown) == 6 and all(it.from_cad for it in shown)
    numbers = [i + 1 for i, it in enumerate(welds.items(sc)) if it.from_cad]
    assert numbers == list(range(8, 14))                     # what the stop's text says


def test_the_drawn_stops_look_close(built):
    """B8 F1 row 7: each drawn hose / chain / cable stop looks through its own close camera."""
    bpy, folder, _out = built
    tour.open_set(folder, "9.9.9", "flex_drawn")
    sc = bpy.context.scene
    for sid, (cam, _root) in tour.DRAWN_CLOSE.items():
        assert tour.apply(tour.find(sid), sc) == []
        assert sc.camera is not None and sc.camera.name == cam, (sid, sc.camera)


def test_go_makes_the_web_3d_model(built):
    """T2: Go on the web 3D stop saves the file; the panel's Open page then has it."""
    bpy, folder, _out = built
    built.need(tour.find("web3d").set)
    tour.open_set(folder, "9.9.9", tour.HUB_SET)
    sc = bpy.context.scene
    w = sc.fresing.web3d
    w.last_path = w.last_html = ""
    assert bpy.ops.fresing.tour_go(stop="web3d") == {"FINISHED"}
    w = bpy.context.scene.fresing.web3d
    assert os.path.isfile(w.last_path) and os.path.isfile(w.last_html)
    assert os.path.dirname(w.last_path) == tour.files_dir(folder, "9.9.9")


def test_a_learning_project_keeps_education(built, monkeypatch):
    """P5: a user whose workspace is Education & training keeps it in a learning set (never in the tester's hub)."""
    bpy, folder, _out = built
    from fresing_render.blender import learning, ops_tour, workspaces
    from fresing_render.core import workspaces as W
    edu = W.builtin("education").name
    tour.open_set(folder, "9.9.9", "faces")
    sc = bpy.context.scene
    assert workspaces.name_of(sc) == W.DEFAULT                 # the hub is made in All functions
    monkeypatch.setattr(workspaces, "default_name", lambda: W.DEFAULT)
    assert learning.keep_education(sc) is False                # another workspace: nothing changes
    monkeypatch.setattr(workspaces, "default_name", lambda: edu)
    monkeypatch.setitem(ops_tour.TEST, "on", True)
    assert learning.keep_education(sc) is False                # the tester sees every function
    monkeypatch.setitem(ops_tour.TEST, "on", False)
    assert learning.keep_education(sc) is True and workspaces.name_of(sc) == edu
    workspaces.use_all(sc)


def test_the_backup_stop_asks_nothing(built):
    """B8 F1 row 11: the backup Go makes is marked dealt with – no "A newer backup … replace?" question."""
    bpy, folder, _out = built
    from fresing_render.blender import backups
    st = tour.find("backups")
    tour.open_set(folder, "9.9.9", st.set)
    sc = bpy.context.scene
    assert tour.apply(st, sc) == []
    b, _mt = backups.offer()
    assert b is None


# task 0447: the Learning hub for learners
# ---------------------------------------------------------------------------

def test_view_asks_before_leaving_any_dirty_project(monkeypatch):
    from types import SimpleNamespace

    from fresing_render.blender import ops_learning, tour
    asked = []
    wm = SimpleNamespace(invoke_confirm=lambda op, ev, **kw: asked.append(kw["title"]) or {"RUNNING_MODAL"})
    ctx = SimpleNamespace(window_manager=wm, scene=object())
    op = SimpleNamespace(execute=lambda c: {"FINISHED"})
    fake = SimpleNamespace(data=SimpleNamespace(is_dirty=True))
    monkeypatch.setattr(ops_learning, "bpy", fake)
    monkeypatch.setattr(tour, "is_tour", lambda sc: False)
    assert ops_learning.FRESING_OT_learn_view.invoke(op, ctx, None) == {"RUNNING_MODAL"} and asked
    asked.clear()
    monkeypatch.setattr(tour, "is_tour", lambda sc: True)
    assert ops_learning.FRESING_OT_learn_view.invoke(op, ctx, None) == {"RUNNING_MODAL"} and asked
    asked.clear()
    monkeypatch.setattr(tour, "is_tour", lambda sc: False)
    fake.data.is_dirty = False
    assert ops_learning.FRESING_OT_learn_view.invoke(op, ctx, None) == {"FINISHED"} and not asked


def test_one_progress_line_for_card_status_bar_and_menu(monkeypatch):
    """B1 row 11 / B3 row 20: every place reads the same count; it never goes back."""
    from fresing_render.blender import hub_progress, ops_tour
    hub_progress.STATE.update(start=0.0, expected=600.0, left=None, seen=0, only="")
    monkeypatch.setattr(ops_tour, "building", lambda: {"running": True, "done": 6, "total": 59, "step": "Crane"})
    first = ops_tour.progress_text()
    assert "project 7 of 59" in first and first == f"{hub_progress.line(ops_tour.building())}"
    monkeypatch.setattr(ops_tour, "building", lambda: {"running": True, "done": 2, "total": 59, "step": "Mill"})
    assert "project 7 of 59" in ops_tour.progress_text()            # a lower number is never shown after a higher one


def test_the_test_tours_words_show_only_in_a_test_tour():
    from fresing_render.blender import ops_tour
    assert ops_tour.test_mode() is False
    ops_tour.TEST["on"] = True
    assert ops_tour.test_mode() is True
    ops_tour.TEST["on"] = False
