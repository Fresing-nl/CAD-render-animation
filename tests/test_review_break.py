"""Task 0776 – the independent tester's attacks on lasting ids and the review folder (review RV0).

Written by an agent that did not write the code, to break it. A test marked ``xfail(strict=True)`` shows a fault that
stands (its reason says what goes wrong); a plain test is an attack that held. Pure-Python attacks first, then the
ones on a real project (Blender as a module; the test tour's crane, mechanisms, gantry and the split-bodies model)."""

import json
import os

import pytest

from fresing_render.core import review_store as S
from fresing_render.core import review_things as T

DATA = os.path.join(os.path.dirname(__file__), "data")
ME = {"id": "w-0123456789ab", "name": "me"}
OTHER = {"id": "w-fedcba987654", "name": "colleague"}


def _folder(tmp_path):
    return str(tmp_path / "crane_review")


# =================================================================================================== the folder (pure)

_APPENDER = """
import sys
from fresing_render.core import review_store as S
folder, wid, about, n = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
st = S.Store(folder, {"id": wid, "name": "p"})
for i in range(n):
    st.append("note", f"{about}-{i % 7}", {"text": "x" * 1500 + str(i)})
"""


def test_two_processes_append_at_once_every_line_whole(tmp_path):
    """Two writers, and also two processes of ONE writer (one PC, two app windows), appending at the same moment."""
    import subprocess
    import sys
    f = _folder(tmp_path)
    S.Store(f, ME).make()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = dict(os.environ, PYTHONPATH=root)
    procs = [subprocess.Popen([sys.executable, "-c", _APPENDER, f, w["id"], about, "300"], env=env)
             for w, about in ((ME, "n-a"), (ME, "n-b"), (OTHER, "n-c"))]
    assert [p.wait(timeout=120) for p in procs] == [0, 0, 0]
    r = S.Store(f, ME).read()
    assert len(r.lines) == 900 and not r.left_out
    assert {d["w"] for d in r.lines} == {ME["id"], OTHER["id"]}


@pytest.mark.xfail(strict=True, reason="a writer that stopped half-way through a line (crash, full disk) leaves no "
                                       "line end: the NEXT whole line it appends is glued to the half one and lost "
                                       "(counted as 1 line 'not readable') – append never checks the file ends in a "
                                       "line break")
def test_a_half_last_line_does_not_swallow_the_next_line(tmp_path):
    f = _folder(tmp_path)
    st = S.Store(f, ME)
    st.append("note", "n-1", {"text": "first"})
    with open(st.my_file, "ab") as fh:              # the app stopped while writing this line
        fh.write(b'{"e":"note","id":"n-2","n":1,"t":"x","w":"' + ME["id"].encode() + b'"')
    S.Store(f, ME).append("note", "n-3", {"text": "written after the restart"})
    ids = [d["id"] for d in S.Store(f, ME).read().lines]
    assert "n-3" in ids


def test_a_half_last_line_waits_and_counts_nothing(tmp_path):
    f = _folder(tmp_path)
    st = S.Store(f, ME)
    st.append("note", "n-1", {"text": "a"})
    with open(st.my_file, "ab") as fh:
        fh.write(b'{"e":"note","id":"n-2"')
    r = S.Store(f, ME).read()
    assert [d["id"] for d in r.lines] == ["n-1"] and not r.left_out


def test_foreign_and_malformed_lines_are_left_out_and_counted(tmp_path):
    f = _folder(tmp_path)
    st = S.Store(f, OTHER)
    st.append("note", "n-ok", {"text": "fine"})
    w = OTHER["id"]
    good = {"e": "note", "id": "n-x", "n": 1, "t": "t", "w": w}
    bad = [b"not json at all",
           b'{"e":"note","id":"n-1","n":1,"t":"t","w":"' + w.encode() + b'","x":NaN}',
           b'{"e":"note","id":"n-1","n":1,"t":"t","w":"' + w.encode() + b'","x":Infinity}',
           b"[1, 2, 3]",
           b'"a text"',
           json.dumps(dict(good, v=2)).encode(),                  # a newer version
           json.dumps(dict(good, v=True)).encode(),
           json.dumps(dict(good, e="mystery")).encode(),
           json.dumps(dict(good, id="")).encode(),
           json.dumps(dict(good, id=5)).encode(),
           json.dumps(dict(good, n=True)).encode(),
           json.dumps(dict(good, n=0)).encode(),
           json.dumps(dict(good, n=1.5)).encode(),
           json.dumps(dict(good, t=7)).encode(),
           json.dumps(dict(good, w=ME["id"])).encode(),             # speaks for another writer
           b"\xff\xfe\x00 not utf-8",
           json.dumps(dict(good, text="y" * (S.MAX_LINE + 10))).encode(),
           b'{"e":"note","id":"n-1","n":1' + b',"k":[' * 5000 + b"]" * 5000 + b"}"]   # nested very deep
    with open(st.my_file, "ab") as fh:
        for b in bad:
            fh.write(b + b"\n")
        fh.write(b"\n\n   \n")                                      # blank lines are no lines
    r = S.Store(f, ME).read()
    assert [d["id"] for d in r.lines] == ["n-ok"]
    assert len(r.left_out) == len(bad), r.left_out
    assert "newer version" in r.says()


def test_lookalike_writer_file_names_never_count(tmp_path):
    f = _folder(tmp_path)
    S.Store(f, ME).append("note", "n-1", {"text": "mine"})
    line = {"e": "note", "id": "n-1", "n": 99, "t": "z", "w": ME["id"], "text": "replaced"}
    names = ["W-0123456789ab.frreview", "w-0123456789AB.frreview", "w\u20110123456789ab.frreview",
             "w-0123456789ab (conflicted copy).frreview", "w-0123456789ab.FRREVIEW", "w-0123456789ab.frreview ",
             "w-０123456789ab.frreview", "w-0123456789ab\u200b.frreview", "w-0123456789aЬ.frreview",
             "w-0123456789ab.frreview.part", "w-0123456.frreview", "w-0123456789abcdef0.frreview"]
    for n in names:
        try:
            with open(os.path.join(f, n), "w", encoding="utf-8") as fh:
                fh.write(json.dumps(line) + "\n")
        except OSError:
            pass
    r = S.Store(f, ME).read()
    assert [d.get("text") for d in r.lines] == ["mine"]
    # a line in a well-named file of ANOTHER writer that claims to be mine is left out too
    with open(os.path.join(f, OTHER["id"] + ".frreview"), "w") as fh:
        fh.write(json.dumps(line) + "\n")
    assert [d.get("text") for d in S.Store(f, ME).read().lines] == ["mine"]


def test_a_writer_id_must_be_the_apps_form():
    for bad in ({"id": "W-0123456789AB"}, {"id": "w-012"}, {"id": "w-0123456789ab/../x"}, {"id": 5}, "w-0123456789ab",
                {"id": "w-0123456789ab\n"}, {}):
        with pytest.raises(S.Refused):
            S.Store("/nonexistent", bad)


@pytest.mark.parametrize("what", ["folder", "my file"])
def test_links_and_files_in_the_way_are_refused_in_words(tmp_path, what):
    f = _folder(tmp_path)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    if what == "folder":
        os.symlink(elsewhere, f)
    else:
        S.Store(f, ME).make()
        os.symlink(elsewhere / "x.frreview", os.path.join(f, ME["id"] + ".frreview"))
    with pytest.raises(S.Refused):
        S.Store(f, ME).append("note", "n-1", {"text": "a"})
    assert not os.listdir(elsewhere)


def test_the_folder_name_taken_by_a_file(tmp_path):
    f = _folder(tmp_path)
    open(f, "w").close()
    with pytest.raises(S.Refused):
        S.Store(f, ME).append("note", "n-1", {})
    assert S.Store(f, ME).read().lines == []


def test_in_as_a_link_is_never_read(tmp_path):
    f = _folder(tmp_path)
    S.Store(f, ME).make()
    other = tmp_path / "other"
    other.mkdir()
    (other / "x.frnotes").write_text(json.dumps({"e": "note", "id": "n-9", "n": 1, "t": "t", "w": "x-0123456789"}) + "\n")
    os.rmdir(os.path.join(f, "in"))
    os.symlink(other, os.path.join(f, "in"))
    assert S.Store(f, ME).read().lines == []


@pytest.mark.xfail(strict=True, reason="'in' (or 'pictures') is a FILE and project.json is not there yet: append "
                                       "raises FileExistsError – a crash, not a refusal in words")
def test_in_taken_by_a_file_is_refused_in_words(tmp_path):
    f = _folder(tmp_path)
    os.makedirs(f)
    open(os.path.join(f, "in"), "w").close()
    try:
        S.Store(f, ME).append("note", "n-1", {"text": "a"})
    except S.Refused:
        pass


@pytest.mark.xfail(strict=True, reason="project.json is a FOLDER: append raises IsADirectoryError (a crash, not a "
                                       "refusal in words) and leaves 'project.json.w-….part' behind")
def test_project_json_as_a_folder_is_refused_in_words(tmp_path):
    f = _folder(tmp_path)
    os.makedirs(os.path.join(f, "project.json"))
    try:
        S.Store(f, ME).append("note", "n-1", {"text": "a"})
    except S.Refused:
        pass
    assert not [n for n in os.listdir(f) if n.endswith(".part")]


def test_a_half_written_project_json(tmp_path):
    f = _folder(tmp_path)
    st = S.Store(f, ME)
    st.make()
    with open(st.head_file, "w") as fh:
        fh.write('{"review": 1, "project": "ab')
    st2 = S.Store(f, OTHER)
    assert st2.head().get("broken") and st2.owner() == {}
    st2.append("note", "n-1", {"text": "still written"})        # the lists still open and work
    assert [d["id"] for d in st2.read().lines] == ["n-1"]
    for odd in ('{"review": 1, "project": 5}', '[]', '{"project": "x", "owner": "w-0123456789ab"}', "", "null",
                '{"project": "x", "owner": {"id": "w-0123456789ab"}, "made": NaN}'):
        with open(st.head_file, "w") as fh:
            fh.write(odd)
        h = S.Store(f, ME).head()
        assert isinstance(h, dict)
        S.Store(f, ME).owner()


@pytest.mark.xfail(strict=True, reason="two writers making the folder at the same moment: both see no project.json, "
                                       "the second's os.replace overwrites the first's – the first writer was told "
                                       "(and stamps its project with) a project id the folder no longer has")
def test_two_writers_make_the_folder_at_once_agree_on_its_project(tmp_path, monkeypatch):
    f = _folder(tmp_path)
    a, b = S.Store(f, ME), S.Store(f, OTHER)
    real_replace = S.os.replace
    state = {"inside": False}

    def replace(src, dst):                   # B runs its whole make() while A is between its check and its rename
        if not state["inside"] and dst.endswith("project.json"):
            state["inside"] = True
            state["b"] = b.make()["project"]
        return real_replace(src, dst)
    monkeypatch.setattr(S.os, "replace", replace)
    got_a = a.make()["project"]
    monkeypatch.undo()
    final = S.Store(f, ME).head()["project"]
    assert got_a == final and state["b"] == final


def test_nan_infinity_objects_in_a_body_refused_nothing_written(tmp_path):
    f = _folder(tmp_path)
    st = S.Store(f, ME)
    st.make()
    for body in ({"x": float("nan")}, {"x": float("inf")}, {"x": -float("inf")}, {"x": object()}, {"x": {1, 2}},
                 {"x": b"bytes"}, {"x": [[[[[[1]]]]]]}, {"x": list(range(65))}, {"x": complex(1, 2)},
                 {"x": {"k": float("nan")}}):
        with pytest.raises(S.Refused):
            st.append("note", "n-1", body)
    assert not os.path.exists(st.my_file) or os.path.getsize(st.my_file) == 0
    with pytest.raises(S.Refused):
        S.number(float("nan"))
    with pytest.raises(S.Refused):
        S.number("75")
    with pytest.raises(S.Refused):
        S.number(True)


@pytest.mark.xfail(strict=True, reason="an int too long to print (more than 4,300 digits) passes plain(): append "
                                       "raises ValueError from json.dumps – a crash, not a refusal in words")
def test_a_huge_whole_number_is_refused_in_words(tmp_path):
    st = S.Store(_folder(tmp_path), ME)
    with pytest.raises(S.Refused):
        st.append("note", "n-1", {"x": 10 ** 5000})


@pytest.mark.xfail(strict=True, reason="ONE line in a colleague's file whose counter has 4,300 digits (readable) "
                                       "makes every later line of mine about that note crash (n + 1 cannot be "
                                       "printed) – a foreign line stops my writing")
def test_a_colleagues_huge_counter_does_not_stop_my_answers(tmp_path):
    f = _folder(tmp_path)
    S.Store(f, ME).make()
    with open(os.path.join(f, OTHER["id"] + ".frreview"), "w") as fh:
        fh.write('{"e":"note","id":"n-1","n":' + "9" * 4300 + ',"t":"x","w":"' + OTHER["id"] + '"}\n')
    S.Store(f, ME).append("answer", "n-1", {"text": "my answer"})


@pytest.mark.xfail(strict=True, reason="record_body's parts count is int()-ed unchecked: NaN, infinity or a text "
                                       "raise ValueError / OverflowError instead of a refusal in words")
@pytest.mark.parametrize("n", [float("nan"), float("inf"), "x"])
def test_a_records_parts_count_is_refused_in_words(n):
    with pytest.raises(S.Refused):
        S.record_body("r-1", 1, "t", T.link("joint", "abc123", "Boom"), field="rot_max", parts={"n": n})


@pytest.mark.xfail(strict=True, reason="'needs' given as one text ('c-41aa') is kept as its letters "
                                       "['c', '-', '4', …] without a word – a wrong record")
def test_needs_as_one_text_is_not_split_into_letters():
    body = S.record_body("r-1", 1, "t", T.link("joint", "abc123", "Boom"), field="rot_max", needs="c-41aa")
    assert body["needs"] == ["c-41aa"]


@pytest.mark.xfail(strict=True, reason="two keys of a body that differ only by a control character or spaces are "
                                       "folded into ONE by clean(): one value is dropped without a word")
def test_two_keys_are_never_merged_silently():
    try:
        out = S.plain({"limit\n": 1.0, "limit": 2.0})
    except S.Refused:
        return
    assert len(out) == 2


def test_record_body_refuses_what_it_does_not_know():
    lk = T.link("joint", "abc123", "Boom")
    for kw in ({"op": "move"}, {"field": ""}, {"sort": "x"}, {"state": "x"}, {"unit": "inch"}, {"step": -1},
               {"step": True}, {"step": 1.0}, {"proposed": float("nan")}, {"before": float("inf")},
               {"thing": {"kind": "joint"} | {"id": 5}}, {"thing": "Boom"}, {"thing": {"kind": "nope", "id": "",
                                                                                     "name": "x"}}):
        args = dict(run="r-1", step=1, title="t", thing=lk, field="rot_max")
        args.update(kw)
        with pytest.raises(S.Refused):
            S.record_body(**args)
    with pytest.raises(S.Refused):
        S.run_body("x", "chatgpt")
    with pytest.raises(S.Refused):
        S.set_body(float("nan"), "me", "applied")


def test_fold_order_is_the_same_whatever_the_file_order(tmp_path):
    f = _folder(tmp_path)
    a, b = S.Store(f, ME), S.Store(f, OTHER)
    for i in range(3):
        a.append("note", "n-1", {"i": i})
        b.append("answer", "n-1", {"i": i})
    one = [(d["w"], d["n"]) for d in S.Store(f, ME).read().lines]
    two = [(d["w"], d["n"]) for d in S.fold(list(reversed(S.Store(f, OTHER).read().lines)))]
    assert one == two
    assert [d["n"] for d in S.by_id(S.Store(f, ME).read().lines)["n-1"]] == sorted(
        d["n"] for d in S.Store(f, ME).read().lines)


# =================================================================================================== links (pure)

def test_resolve_never_guesses():
    a, b = T.Thing("joint", "aaa111", "Boom", order=0), T.Thing("joint", "aaa111", "Boom", order=1)
    # two holding one id, not made unique by the caller: gone with the reason
    r = T.resolve([a, b], T.link("joint", "aaa111", "Boom"))
    assert r["state"] == T.GONE and "cannot tell" in r["says"]
    # made unique: the earlier keeps it
    r = T.resolve(T.unique([T.Thing("joint", "aaa111", "Boom", order=1), T.Thing("joint", "aaa111", "Boom", order=0)]),
                  T.link("joint", "aaa111", "Boom"))
    assert r["thing"].order == 0 and r["how"] == "id"
    # two by one name, the link has no id: gone, never the first
    r = T.resolve([T.Thing("joint", "", "Boom"), T.Thing("joint", "", "Boom")], T.link("joint", "", "Boom"))
    assert r["state"] == T.GONE and "2 joints are called" in r["says"]
    # a thing with ANOTHER id and the link's name is another thing
    r = T.resolve([T.Thing("joint", "bbb222", "Boom")], T.link("joint", "aaa111", "Boom"))
    assert r["state"] == T.GONE
    # a link of another kind never lands on a joint of that name
    r = T.resolve([T.Thing("joint", "aaa111", "Boom")], T.link("cylinder", "aaa111", "Boom"))
    assert r["state"] == T.GONE
    # a name-only find is never writable
    r = T.resolve([T.Thing("joint", "", "Boom")], T.link("joint", "aaa111", "Boom"))
    assert r["how"] == "name" and not T.writable(r) and "name only" in T.says(r)


def test_part_links_never_guess():
    p = T.Part("part", "", "M#1/BOLT#1", [0.0, 0.0, 0.0], "BOLT")
    q = T.Part("part", "", "M#1/BOLT#1", [1.0, 0.0, 0.0], "BOLT")
    lk = T.part_link("part", "M#1/BOLT#1", "abc123", [0.0, 0.0, 0.0], "BOLT")
    assert T.resolve_part([p, q], lk)["state"] == T.GONE                   # two with one CAD path
    assert T.resolve_part([q], lk)["state"] == T.GONE                      # moved 1 m: not the one meant
    assert T.resolve_part([p], lk)["how"] == "uid"
    held = T.Part("part", "zzz999", "M#1/BOLT#1", [0.0, 0.0, 0.0], "BOLT")
    assert T.resolve_part([held], lk)["state"] == T.GONE                   # it holds another late id
    named = T.part_link("part", "", "", None, "BOLT")
    two = [T.Part("part", "", "a", None, "BOLT"), T.Part("part", "", "b", None, "BOLT")]
    assert T.resolve_part(two, named)["state"] == T.GONE
    assert not T.writable(T.resolve_part(two[:1], named))


def test_links_that_cannot_be_read():
    for bad in (None, "joint Boom", 5, [], {"kind": "nope", "id": "", "name": "x"}, {"kind": "joint", "id": 5},
                {"kind": "joint", "id": "", "name": None}, {"kind": "step", "id": "", "name": "x", "in": "A"},
                {"kind": "step", "id": "", "name": "x", "in": {"kind": "lead", "id": "", "name": "A"}},
                {"kind": "joint", "id": "", "name": "x", "in": {"kind": "animation", "id": "", "name": "A"}},
                {"kind": "part", "id": "u", "name": "x", "cad": [0, 0, float("nan")]},
                {"kind": "part", "id": "u", "name": "x", "cad": [True, 0, 0]},
                {"kind": "part", "id": "u", "name": "x", "pid": "a b"}, {"kind": "joint", "id": "", "name": "", "field": 3}):
        assert not T.is_link(bad), bad
    with pytest.raises(ValueError):
        T.link("nope", "", "x")
    deep = {"kind": "step", "id": "", "name": "x", "in": {"kind": "animation", "id": "", "name": "A",
                                                           "in": {"kind": "animation", "id": "", "name": "B"}}}
    assert not T.is_link(deep)


# =================================================================================================== a real project

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, tour  # noqa: E402
from fresing_render.blender import review_things as R  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _make(set_id, folder):
    ts = tour.SETS[set_id]
    scene = tour._fresh(ts.models, str(folder))
    ts.build(tour.Build(scene, str(folder), "0776b"))
    bpy.context.view_layer.update()
    R.REMEMBER.clear()
    return bpy.context.scene


def _update(scene, step):
    root = build.model_roots(scene)[0]
    res = bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step), quality="draft", update_root=root.name)
    assert res == {"FINISHED"}, res
    bpy.context.view_layer.update()
    return bpy.context.scene


@pytest.fixture()
def crane(tmp_path):
    return _make("crane", tmp_path)


@pytest.mark.parametrize("rev", ["test_crane_a.step", "test_crane_b.step"])
def test_everything_renamed_into_each_others_names_then_a_model_update(tmp_path, rev):
    """Joints swap names; the cylinder, a lead motion and a camera take the joints' names; every link (and every
    part link) still lands on the same thing after a model update to the same and to the next revision."""
    sc = _make("crane", tmp_path)
    s = sc.fresing
    boom, trolley = s.joints["Boom"], s.joints["Trolley"]
    kinds = {"Boom": boom.kind, "Trolley": trolley.kind}
    lj = {n: R.link_to(sc, "joint", s.joints[n]) for n in ("Boom", "Trolley")}
    lc = R.link_to(sc, "cylinder", s.cylinders[0])
    from fresing_render.blender import cylinders
    cyl_parts = sorted(o.name for o in cylinders.barrel_objs(s.cylinders[0]))
    leads = {lm.name: (R.link_to(sc, "lead", lm), len(lm.rows)) for lm in s.lead_motions}
    rows = [(R.link_to(sc, "lead_row", r, lm), r.joint) for lm in s.lead_motions for r in lm.rows if r.joint]
    cams = {o.name: R.link_to(sc, "camera", o) for o in sc.objects if o.type == "CAMERA"}
    parts = {o.name: (R.link_to(sc, "part" if o.type == "MESH" else "assembly", o), o.get(build.PROP_UID))
             for o in sc.objects if o.get(build.PROP_UID)}
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "crane.blend"))
    sc = bpy.context.scene
    s = sc.fresing
    s.joints["Boom"].name = "tmp"
    s.joints["Trolley"].name = "Boom"
    s.joints["tmp"].name = "Trolley"
    s.cylinders[0].name = "Trolley"
    s.lead_motions[0].name, s.lead_motions[1].name = "Boom", "Trolley"
    cam_objs = [o for o in sc.objects if o.type == "CAMERA"]
    cam_objs[0].name, cam_objs[1].name = "Boom", "Trolley"
    sc = _update(sc, rev)
    s = sc.fresing
    for old, lk in lj.items():
        r = R.resolve(sc, lk)
        assert r["how"] == "id" and r["thing"].ref.kind == kinds[old], old
    r = R.resolve(sc, lc)
    assert r["how"] == "id" and sorted(o.name for o in cylinders.barrel_objs(r["thing"].ref)) == cyl_parts
    for name, (lk, n) in leads.items():
        r = R.resolve(sc, lk)
        assert r["how"] == "id" and len(r["thing"].ref.rows) == n, name
    for lk, joint in rows:
        r = R.resolve(sc, lk)
        assert r["how"] == "id", lk
    cams_now = {R.id_of("camera", o): o for o in sc.objects if o.type == "CAMERA"}
    for name, lk in cams.items():
        r = R.resolve(sc, lk)
        assert r["how"] == "id" and r["thing"].ref == cams_now[lk["id"]], name
    seen = {}
    for name, (lk, uid) in parts.items():
        r = R.resolve(sc, lk)
        if r["thing"] is None:
            continue
        ob = r["thing"].ref
        assert ob.get(build.PROP_NAME) == lk["name"], name                 # (revision B lifts the cover 50 mm)
        assert ob.name not in seen, (name, seen.get(ob.name))
        seen[ob.name] = name


def test_mechanisms_swapped_names_and_a_model_update(tmp_path):
    sc = _make("linkage", tmp_path)
    s = sc.fresing
    kinds = {m.name: m.kind for m in s.mechanisms}
    links = {m.name: R.link_to(sc, "mechanism", m) for m in s.mechanisms}
    a, b = s.mechanisms[0].name, s.mechanisms[2].name
    s.mechanisms[0].name = "tmp"
    s.mechanisms[2].name = a
    s.mechanisms[0].name = b
    sc = _update(sc, tour.SETS["linkage"].models[0])
    for name, lk in links.items():
        r = R.resolve(sc, lk)
        assert r["how"] == "id" and r["thing"].ref.kind == kinds[name], name


def test_gantry_joints_keep_their_ids_through_save_reopen_and_update(tmp_path):
    sc = _make("gantry", tmp_path)
    p = str(tmp_path / "g.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    before = {t.name: t.id for t in R.things(bpy.context.scene, "joint")}
    bpy.ops.wm.open_mainfile(filepath=p)
    assert {t.name: t.id for t in R.things(bpy.context.scene, "joint")} == before
    sc = _update(bpy.context.scene, tour.SETS["gantry"].models[0])
    assert {t.name: t.id for t in R.things(sc, "joint")} == before


def test_a_duplicated_camera_renamed_to_sort_first_never_takes_the_id(crane, tmp_path):
    """Blender's duplicate copies fr_id; the copy is named so it loads FIRST after a reopen; undo / redo between."""
    sc = crane
    cam = next(o for o in sc.objects if o.type == "CAMERA")
    lk = R.link_to(sc, "camera", cam)
    cam_name = cam.name
    bpy.ops.ed.undo_push(message="a")
    dup = cam.copy()
    dup.name = "AAA copy"
    sc.collection.objects.link(dup)
    bpy.ops.ed.undo_push(message="dup")
    bpy.ops.ed.undo_push(message="b")
    bpy.ops.ed.undo()
    bpy.ops.ed.undo()
    bpy.ops.ed.redo()
    sc = bpy.context.scene
    r = R.resolve(sc, lk)
    assert r["how"] == "id" and r["thing"].ref.name == cam_name
    p = str(tmp_path / "c.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    bpy.ops.wm.open_mainfile(filepath=p)
    sc = bpy.context.scene
    r = R.resolve(sc, lk)
    assert r["how"] == "id" and r["thing"].ref.name != "AAA copy"
    ids = [R.id_of("camera", o) for o in sc.objects if o.type == "CAMERA"]
    assert len(set(ids)) == len(ids)


def test_a_duplicated_part_then_a_model_update_before_any_save(crane):
    sc = crane
    part = next(o for o in sc.objects if o.type == "MESH" and o.get(build.PROP_UID))
    lk = R.link_to(sc, "part", part)
    dup = part.copy()
    sc.collection.objects.link(dup)
    sc = _update(sc, "test_crane_a.step")
    holders = [o for o in sc.objects if o.get(R.FR_ID) == lk["pid"]]
    assert len(holders) == 1
    r = R.resolve(sc, lk)
    assert r["how"] == "id" and r["thing"].ref.get(build.PROP_UID) == lk["id"]


@pytest.mark.xfail(strict=True, reason="undo puts a remembered id back by the lead motion's NAME and PLACE: a lead "
                                       "motion removed and made again under the same name (no undo between the save "
                                       "and the remove), then Ctrl+Z – the REMOVED one comes back with the new one's "
                                       "id; a link to the new one finds the old one by id (writable)")
def test_undo_never_gives_a_new_things_id_to_the_old_one(crane):
    sc = crane
    s = sc.fresing
    bpy.ops.ed.undo_push(message="start")
    name, rows = s.lead_motions[0].name, len(s.lead_motions[0].rows)
    s.lead_motions.remove(0)
    bpy.ops.ed.undo_push(message="removed")
    z = s.lead_motions.add()
    z.name = name
    s.lead_motions.move(len(s.lead_motions) - 1, 0)
    bpy.ops.ed.undo_push(message="a new one, same name, same place")
    R._before_save()                                                # a save gives it its id (no undo step)
    sc = bpy.context.scene
    lk = R.link_to(sc, "lead", sc.fresing.lead_motions[0])          # a note on the NEW lead motion (0 rows)
    bpy.ops.ed.undo()
    bpy.ops.ed.undo()                                               # back before the remove
    sc = bpy.context.scene
    r = R.resolve(sc, lk)
    assert not (r["how"] == "id" and len(r["thing"].ref.rows) == rows)


@pytest.mark.xfail(strict=True, reason="rename (its own undo step), save, link, Ctrl+Z: the lead motion is back under "
                                       "its earlier name and its id is not put back (undo keys list items by name) – "
                                       "the link says 'no longer in the project' and the next save gives it a NEW "
                                       "id, so every link made since the save is lost for good")
def test_undo_past_a_rename_keeps_the_id(crane, tmp_path):
    sc = crane
    bpy.ops.ed.undo_push(message="start")
    sc.fresing.lead_motions[1].name = "Renamed"
    bpy.ops.ed.undo_push(message="renamed")
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "x.blend"))
    sc = bpy.context.scene
    lk = R.link_to(sc, "lead", sc.fresing.lead_motions[1])
    bpy.ops.ed.undo()
    r = R.resolve(bpy.context.scene, lk)
    assert r["thing"] is not None and r["how"] == "id"


def test_undo_after_a_link_outside_a_button_and_redo(crane):
    sc = crane
    bpy.ops.ed.undo_push(message="one")
    lk = R.link_to(sc, "lead", sc.fresing.lead_motions[2])         # a link gives the id: no undo step of its own
    lc = R.link_to(sc, "cylinder", sc.fresing.cylinders[0])
    sc.fresing.lead_motions[0].description = "changed"
    bpy.ops.ed.undo_push(message="two")
    bpy.ops.ed.undo()
    bpy.ops.ed.redo()
    bpy.ops.ed.undo()
    sc = bpy.context.scene
    for link in (lk, lc):
        r = R.resolve(sc, link)
        assert r["how"] == "id", link


@pytest.mark.xfail(strict=True, reason="'Use these poses' / Record rebuild a lead motion's rows (lead_motions.set_rows "
                                       "clears and adds): every row loses its id – a row link is found by its joint's "
                                       "name only (shown, never written)")
def test_a_lead_motions_rows_keep_their_ids_when_the_rows_are_set_again(crane):
    from fresing_render.blender import lead_motions
    sc = crane
    lm = sc.fresing.lead_motions[0]
    lk = R.link_to(sc, "lead_row", lm.rows[0])
    lead_motions.set_rows(lm, lead_motions.to_core(lm).rows)        # the same rows again
    assert R.resolve(sc, lk)["how"] == "id"


@pytest.mark.xfail(strict=True, reason="'New pins' (ops_cylinders.repin) removes the cylinder and makes it with "
                                       "create_local – its id is not carried as cylinders.rebuild carries it: the "
                                       "cylinder is found by its name only")
def test_a_cylinder_given_new_pins_keeps_its_id(crane):
    from fresing_render.blender import cylinders, ops_cylinders
    sc = crane
    c = sc.fresing.cylinders[0]
    lk = R.link_to(sc, "cylinder", c)
    fw, pw = c.frame.matrix_world.copy(), c.pin.matrix_world.copy()
    b0, r0 = cylinders.barrel_objs(c)[0], cylinders.rod_objs(c)[0]
    ops_cylinders.repin(sc, c, (fw.translation, fw.col[2].xyz, c.frame.parent or b0),
                        (pw.translation, pw.col[2].xyz, c.pin.parent or r0))      # the same pins again
    assert R.resolve(sc, lk)["how"] == "id"


@pytest.mark.xfail(strict=True, reason="a lead motion row copied whole (its fr_id with it) and moved ABOVE the "
                                       "original takes the id: unique() keeps it for the earlier in the list, not the "
                                       "first holder – a link to the original finds the copy by id (writable). No "
                                       "button copies a row whole today (a script or a later duplicate button can)")
def test_a_copy_moved_above_its_original_never_takes_the_id(crane):
    from fresing_render.blender import copy
    sc = crane
    lm = sc.fresing.lead_motions[0]
    lk = R.link_to(sc, "lead_row", lm.rows[0])
    nr = lm.rows.add()
    copy._copy_raw(lm.rows[0], nr)
    original = lm.rows[0].joint, lm.rows[0].v1
    nr.v1 = original[1] + 1.0                                         # the copy is changed afterwards
    lm.rows.move(len(lm.rows) - 1, 0)
    r = R.resolve(sc, lk)
    assert r["how"] != "id" or abs(r["thing"].ref.v1 - original[1]) < 1e-6


@pytest.mark.xfail(strict=True, reason="Blender's New Scene > Full Copy copies every camera, lead motion, cylinder "
                                       "with its id; give_all / part_copies look inside one scene only, so after a "
                                       "save the file holds every id twice – a link resolved in the other scene "
                                       "lands on the copy by id")
def test_a_full_copy_of_the_scene_gets_ids_of_its_own_at_save(crane, tmp_path):
    sc = crane
    R.give_all(sc)
    bpy.ops.scene.new(type="FULL_COPY")
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "two.blend"))
    a, b = bpy.data.scenes[0], bpy.data.scenes[1]
    for kind in ("lead", "camera", "cylinder"):
        assert not ({t.id for t in R.things(a, kind)} & {t.id for t in R.things(b, kind)}), kind


def test_a_project_from_a_newer_app_gets_no_ids_by_the_real_switch(crane):
    """Not monkeypatched: the real look-only state of compat."""
    from fresing_render.blender import compat
    sc = crane
    compat.STATE["newer"] = {"format": 10 ** 6, "saved_by": "9.9.9", "path": ""}
    try:
        assert not R.may_write()
        lm = sc.fresing.lead_motions[0]
        lk = R.link_to(sc, "lead", lm)
        assert lk["id"] == "" and not R.id_of("lead", lm)
        R._before_save()
        assert not any(R.id_of("cylinder", c) for c in sc.fresing.cylinders)
        assert R.confirm(sc, lk, lm) == "" and not R.id_of("lead", lm)
        part = next(o for o in sc.objects if o.type == "MESH" and o.get(build.PROP_UID))
        plk = T.part_link("part", part[build.PROP_UID], "abc123def456", R.cad_place(part), part.name)
        assert R.resolve(sc, plk)["how"] == "uid" and R.FR_ID not in part           # found, nothing written
        R.REMEMBER[("lead", "item", sc.session_uid, "lead", lm.name, 0)] = "abc123def456"
        R._after_undo()
        assert not R.id_of("lead", lm)
    finally:
        compat.STATE["newer"] = None


@pytest.mark.xfail(strict=True, reason="confirm() onto a thing that already holds its OWN id replaces it with the "
                                       "link's: every other link to that thing (by its id) now says 'no longer in "
                                       "the project'")
def test_confirm_never_takes_a_things_own_id_away(crane):
    sc = crane
    b = sc.fresing.lead_motions[3]
    other = R.link_to(sc, "lead", b)                                 # a note already on it
    R.confirm(sc, T.link("lead", T.new_id(), "A lead motion since removed"), b)   # "yes, this one" for another note
    assert R.resolve(sc, other)["thing"] is not None


def test_resolve_with_odd_links_on_a_project(crane):
    sc = crane
    for bad in (None, "Boom", 5, {"kind": "joint"}, {"kind": "nope", "id": "", "name": "x"}, [],
                {"kind": "lead_row", "id": "", "name": "Boom"},
                {"kind": "lead_row", "id": "", "name": "Boom", "in": {"kind": "lead", "id": "zz", "name": "nope"}},
                {"kind": "function", "id": "no.such.function", "name": "x"}):
        r = R.resolve(sc, bad)
        assert r["state"] == T.GONE and r["thing"] is None and r["says"], bad
    # two lead motions given one name: a name-only link is gone, never the first
    sc.fresing.lead_motions[1].name = sc.fresing.lead_motions[2].name
    r = R.resolve(sc, T.link("lead", "", sc.fresing.lead_motions[2].name))
    assert r["state"] == T.GONE and "2 lead motions" in r["says"]
    # the "Set up" lead motion has rows on no joint ("" twice): a row link by name only is gone, never one of them
    lm = next(x for x in sc.fresing.lead_motions if sum(1 for r in x.rows if not r.joint) > 1)
    r = R.resolve(sc, T.link("lead_row", "", "", T.link("lead", R.give_id(sc, "lead", lm), lm.name)))
    assert r["state"] == T.GONE


@pytest.mark.xfail(strict=True, reason="a part split into its bodies: its id goes to the new sub-assembly, so a "
                                       "PART link says 'no longer in the model' – while the part is still there, as "
                                       "a sub-assembly of bodies (the words are wrong)")
def test_a_part_split_into_its_bodies(tmp_path):
    from fresing_render.blender import import_settings as IS, ops_import
    ops_import.use_cache_root(str(tmp_path / "cache"))
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        addon_utils.enable("cycles", default_set=True)
        sc = bpy.context.scene
        path = os.path.join(DATA, "test_bodies_a.step")
        data = IS.defaults()
        data.update({"picked": [], "paint_look_changed": False})
        data["leave"] = IS.leave_of(data)
        IS.PENDING[IS.path_key(path)] = data
        assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
        unit = next(o for o in sc.objects if o.get(build.PROP_NAME) == "SUPPLIER UNIT")
        lk = R.link_to(sc, "part", unit)
        assert bpy.ops.fresing.split_bodies("EXEC_DEFAULT", part=unit.name) == {"FINISHED"}
        sc = bpy.context.scene
        holders = [o for o in sc.objects if o.get(R.FR_ID) == lk["pid"]]
        assert len(holders) == 1                                     # the id goes to ONE thing only (held)
        r = R.resolve(sc, lk)
        assert r["thing"] is not None or "no longer in the model" not in r["says"]
    finally:
        ops_import.use_cache_root(None)
