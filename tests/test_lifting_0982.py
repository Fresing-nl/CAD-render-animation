"""0975a. Follow each lift from the gear window to the checked path, film and printed plan."""
import json
from html import unescape

import pytest

bpy = pytest.importorskip("bpy")

import test_gear_rating_0833a_app as A
import test_lifting_mixed_0930b_app as M
import test_lifting_today_0962_independent as B

from fresing_render.core import lifting as L, lifting_library as LL

registered = A.registered


def _check(sc, crane):
    from fresing_render.blender import lifting as BL, lifting_path as LP
    a = sc.fresing.animations.add()
    a.name, a.tail = "Up", 1.0
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration = "JOINT", BL.prefix(crane) + "Hoist", 0, 1.0
    LP.use_animation(sc, "Up")
    LP.check(sc)
    assert not LP.stale(sc)


def _box(case, folder, monkeypatch):
    GN, _, GW, BL, _, _ = A._m()
    cog = case == "centre"
    g = A._two_slings(wll=4.5, length=3) if cog else A._two_slings()
    shackles = [n for n in g.nodes if n["kind"] == "shackle"]
    if case == "library":
        monkeypatch.setattr(BL, "user_folders", lambda: [str(folder)])
        data = dict(A.LS.default_lookup("builtin:SH-8.5"), name="Test bow")
        path = LL.write_item(data, str(folder)).path
        for n in shackles:
            del n["wll"]
            n["ref"] = path
        BL.library(force=True)
    if case == "shackle":
        del shackles[0]["wll"]
    if case == "short":
        link = g.add("master_link", wll=1.6, mass=2)
        for edge in g.links:
            if edge["from"] == g.starts()[0]["id"]:
                edge["from"] = link
        g.link(g.starts()[0]["id"], link)
    x = 1.1 if cog else 1
    sc, c, ld = A._box(5 if cog else 2, g, ((-x, 0), (x, 0)))
    GW.put_on(bpy.context, ld)
    A._hang(sc, c, ld)
    if case == "short":
        g = GN.graph(ld)
        for n in g.nodes:
            if n["kind"] == "round_sling":
                n["length"] = 0.70
        GN.set_graph(ld, g)
        for p in ld.points:
            p.length = 2
        A._hang(sc, c, ld)
    if case == "selection":
        BL.new_box(sc, (2, 1, 1), 50, location=(15, 0, 0), name="Heavy")
        BL.plan(sc).load_index = 0
    _check(sc, c)
    if case == "selection":
        BL.plan(sc).load_index = 1
        ld = BL.active_load(sc)
    if case == "library":
        LL.write_item(dict(data, wll=1.0), str(folder))
        BL.library(force=True)
    if cog:
        BL.ensure_marker(sc, ld).location = (1.05, 0, 0.5)
        A.T._update()
    return sc, c, ld


def _by(rows):
    return {r.id: r for r in rows}


@pytest.mark.parametrize("case", ["selection", "library", "centre", "short", "link", "shackle", "version", "bed"])
def test_from_window_to_film_and_sheet(registered, case, tmp_path, monkeypatch):
    from fresing_render.blender import lifting_path as LP, lifting_zones as Z
    GN, _, _, BL, PL, RG = A._m()
    if case == "bed":
        lift, spot = B.G.cad_beam_onto_a_bed()
        sc, c, ld = lift.sc, lift.c, lift.ld
        BL.plan(sc).clear_structure_m = 0.1
        lift.propose(spot)
        LP.check(sc)
        assert not LP.stale(sc)
        B._keys(lift, 0, -0.6)
    elif case in ("link", "version"):
        sc, c, ld = M._spool(link=0.8)
        if case == "link":
            g = GN.graph(ld)
            del next(n for n in g.nodes if n["kind"] == "master_link")["wll"]
            GN.set_graph(ld, g)
            M.A._hang(sc, c, ld)
        _check(sc, c)
        if case == "version":
            old = LP.result(sc)
            del old["rules"]
            for row in old["rows"]:
                row.update(status=L.OK, use=0.43, words="43 % green")
            BL.plan(sc).path_result = json.dumps(old)
    else:
        sc, c, ld = _box(case, tmp_path, monkeypatch)
    if case in ("library", "centre"):
        path = str(tmp_path / "lift.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
        bpy.ops.wm.open_mainfile(filepath=path)
        sc = bpy.context.scene
        c, ld = BL.active_crane(sc), BL.active_load(sc)
    live = _by(LP.live_rows(sc, force=True))
    panel = _by(LP.rows(sc))
    moments, _, words = PL.moments(sc, c)
    info = PL.info(sc, c, ld, words)
    sheet = _by(info.rows)
    gear = info.gear
    page = tmp_path / "lift.html"
    Z.plan_sheet(sc, str(page))
    html = unescape(page.read_text(encoding="utf-8"))
    for row in sheet.values():
        assert row.words in html
    assert LP.bar_numbers(sc)[1] == LP.P.worst_of(live.values())
    if case in ("short", "link", "shackle"):
        assert not LP.stale(sc) and moments[0][1] is not None
        for rows in live, panel, sheet:
            r = rows["C4"]
            if case == "short":
                assert r.status == L.RED and r.use == pytest.approx(1.25, abs=0.01) and "link" in r.words
            else:
                assert r.status == L.NOT_CHECKED and case in r.words and "no WLL" in r.words
        if case == "short":
            assert gear.over and A._window(ld)[1] == "bad" and LP.worst_so_far(sc) == L.RED
        else:
            assert "no WLL" in gear.summary and "no WLL" in A._window(ld)[2]
            assert LP.worst_so_far(sc) != L.OK
        return
    assert LP.stale(sc) and len(moments) == 1 and moments[0][1] is None
    assert all(r.status == L.NOT_CHECKED and r.use is None and "again" in r.words for r in panel.values())
    assert dict(info.lines)["Checked"] == "the pose shown"
    assert LP.worst_so_far(sc) == L.worst_status([LP.P.worst_of(live.values()), L.NOT_CHECKED])
    if case == "selection":
        # A deferred clearance cannot borrow the previous load's result either.
        waiting = Z.live_row(sc, c, ld, ("another pose",))
        assert waiting.status == L.NOT_CHECKED and not waiting.value
        assert ld.name == "Heavy" and gear is None
        assert sheet["C1"].status == live["C1"].status == L.RED and sheet["C1"].use > 3
    elif case in ("library", "centre"):
        assert gear.over and A._window(ld)[1] == "bad" and RG.stale(sc, ld)
        assert not info.legs and "Hang on the hook again" in info.legs_note
        assert ("limits" if case == "library" else "centre of gravity") in words
        for rows in live, sheet, _by(LP.P.Row.from_dict(r) for r in LP.check(sc)["rows"]):
            assert rows["C4"].status == rows["C2"].status == L.NOT_CHECKED
            assert "Hang on the hook again" in rows["C4"].words
        from fresing_render.blender import animation
        animation.clear_keys(sc)
        A._hang(sc, c, ld)
        row = _by(LP.live_rows(sc, force=True))["C4"]
        assert row.status == L.RED and round(row.use * 100) == (143 if case == "library" else 109)
    elif case == "version":
        assert "older" in words and "older" in panel["C4"].words
        assert gear.over and sheet["C4"].status == live["C4"].status == L.RED
    else:
        assert gear is None and "ground" in words
        sc.frame_set(lift.end)
        assert LP.stale(sc)
        sc.frame_set(1)
        assert LP.stale(sc)
        assert "0.60 m above" in _by(LP.P.Row.from_dict(r) for r in LP.check(sc)["rows"])["GND"].words


def test_three_ship_cranes_keep_their_own_loads(registered):
    from fresing_render.blender import lifting as BL, winch_sea_example as X, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    names = X.set_up(sc)
    X.limits(sc)
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Checks at sea", "25", 8.0
    X.add_lift(sc, a, names)
    plan = BL.plan(sc)
    before = plan.crane_index, plan.load_index
    words, _ = X.check_summary(sc, a.name)
    assert "Off" in words and "Passive" in words and "Active" in words
    assert (plan.crane_index, plan.load_index) == before
    for i, crane in enumerate(plan.cranes):
        assert bpy.ops.fresing.lifting_select(index=i) == {"FINISHED"}
        assert BL.active_load(sc).hung_on == crane.name


def test_check_the_copied_deck_again_under_the_beam(registered):
    """Force the live landing lookup to read the deck while the load rests on it."""
    import test_lifting_today_0962 as D
    from fresing_render.blender import lifting_landing as LG, lifting_path as LP
    lift, point = D.G.cad_beam_onto_a_bed()
    sc, bed = lift.sc, D._bed(lift)
    coll = bpy.data.collections.new("Deck")
    for group in list(bed.users_collection):
        group.objects.unlink(bed)
    coll.objects.link(bed)
    copy = bpy.data.objects.new("Deck copy", None)
    copy.instance_type, copy.instance_collection = "COLLECTION", coll
    sc.collection.objects.link(copy)
    D.T._update()
    lift.propose(point)
    assert D._ground(D._checked(lift)["rows"]) is None
    LG._SEEN.clear()
    assert not LG.look_live(sc, lift.ld)
    copy.location.z -= 0.4
    D.T._update()
    gnd = _by(LP.live_rows(sc, lift.c, lift.ld, force=True))["GND"]
    assert "0.40 m above" in gnd.value


def test_lowering_the_top_of_the_bed_expires_the_path(registered):
    import test_lifting_today_0962 as D
    from fresing_render.blender import lifting as BL, lifting_path as LP
    lift, spot = D.G.cad_beam_onto_a_bed()
    sc, bed = lift.sc, D._bed(lift)
    BL.plan(sc).clear_structure_m = 0.1
    lift.propose(spot)
    bed.shape_key_add(name="Basis")
    lowered = bed.shape_key_add(name="Lowered")
    top = max(p.co.z for p in lowered.data)
    for p in lowered.data:
        if p.co.z == top:
            p.co.z -= 0.6
    lowered.value = 0
    D.T._update()
    assert not any(r["id"] == "GND" for r in LP.check(sc)["rows"])
    assert not LP.stale(sc)
    lowered.value = 1
    D.T._update()
    assert LP.stale(sc)
    assert all(r.status == L.NOT_CHECKED and r.use is None for r in LP.rows(sc))
    row = _by(LP.P.Row.from_dict(r) for r in LP.check(sc)["rows"])["GND"]
    assert row.status == L.RED and "0.60 m above" in row.words
