"""Task 0875b: after an undo the review ids that were lost are put back as before (0776), by looking only at what can have
lost one. The way of 0776 – every object and the content of every list item – is written out here as the reference."""

import random

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import review_things as R  # noqa: E402
from fresing_render.blender import tour  # noqa: E402
from fresing_render.core import review_things as T  # noqa: E402


@pytest.fixture(scope="module")
def crane(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    folder = str(tmp_path_factory.mktemp("0875b"))
    ts = tour.SETS["crane"]
    scene = tour._fresh(ts.models, folder, ts.quality)
    ts.build(tour.Build(scene, folder, "0875b"))
    bpy.context.view_layer.update()
    R.REMEMBER.clear()
    yield bpy.context.scene
    fresing_render.unregister()


# --- the reference: 0776's own way ----------------------------------------------------------------------------------

def old_lists(scene):
    out = {}
    for kind in dict.fromkeys(R.LIST_KINDS):
        for ref, ins, _o in R._rows(scene, kind):
            c = R._container(scene, kind, ref, ins)
            out.setdefault((kind, c), []).append((R._name(kind, ref), R._fp(ref), R.id_of(kind, ref), ref))
    return out


def old_restore(sc, pre):
    held, n = {}, 0

    def put(kind, ref, value):
        nonlocal n
        if R.id_of(kind, ref):
            return
        if kind not in held:
            held[kind] = ({o.get(R.FR_ID) for o in sc.objects if T.is_id(o.get(R.FR_ID))} if kind in T.PART_KINDS
                          else {t.id for t in R.things(sc, kind, sure=False)})
        if value in held[kind]:
            return
        held[kind].add(value)
        h, key = R._holder(kind, ref)
        h[key] = value
        n += 1
    obs = {o.session_uid: o for o in sc.objects}
    for k, value in list(R.REMEMBER.items()):
        if len(k) < 3 or k[1] != "ob":
            continue
        kind = k[0]
        if kind in ("cylinder", "mechanism"):
            ref = next((x for x in getattr(sc.fresing, R.LISTS[kind]) if x.frame is not None
                        and x.frame.session_uid == k[2]), None)
        elif kind == "joint":
            ref = next((j for j in sc.fresing.joints if j.motion is not None and j.motion.session_uid == k[2]), None)
        else:
            ref = obs.get(k[2])
        if ref is not None:
            put(kind, ref, value)
    for ck, after in old_lists(sc).items():
        if ck[0] in ("cylinder", "mechanism"):
            continue
        for i, value in R._match(pre.get(ck, []), after).items():
            put(ck[0], after[i][3], value)
        for name, f, tid, ref in after:
            value = R.REMEMBER.get((ck[0], "item", sc.session_uid, ck[1], name, f)) if not tid else None
            if value:
                put(ck[0], ref, value)
    return n


# --- one state, both ways ---------------------------------------------------------------------------------------------

KINDS = ("joint", "cylinder", "lead", "lead_row", "step", "animation", "scene", "pose", "group", "label", "camera", "part",
         "assembly")


def holders(sc):
    for kind in KINDS:
        for i, (ref, _ins, _o) in enumerate(R._rows(sc, kind)):
            h, key = R._holder(kind, ref)
            if h is not None:
                yield kind, i, ref, h, key


def ids(sc) -> dict:
    return {(kind, i): R._read(h, key) for kind, i, _r, h, key in holders(sc)}


def put_ids(sc, want: dict) -> None:
    for kind, i, _r, h, key in holders(sc):
        if want[kind, i]:
            h[key] = want[kind, i]
        elif key in h:
            del h[key]


@pytest.mark.parametrize("seed", range(12))
def test_the_same_ids_come_back_as_when_everything_was_read(crane, seed):
    """Random things get ids (some written by the app, some come with the project), then random ones lose theirs, and
    some list items are renamed or changed meanwhile, as an undo does."""
    sc, rnd = crane, random.Random(seed)
    put_ids(sc, {k: "" for k in ids(sc)})
    R.REMEMBER.clear()
    rows = list(holders(sc))
    parts = [r for r in rows if r[0] in ("part", "assembly")]
    pool = [r for r in rows if r[0] not in ("part", "assembly")] + rnd.sample(parts, min(8, len(parts)))
    for kind, _i, ref, h, key in pool:
        w = rnd.random()
        if w < 0.5:
            ins = next((a for r, a, _o in R._rows(sc, kind) if r == ref), None)
            R._write(sc, kind, ref, T.new_id(), ins)              # given this session: remembered
        elif w < 0.65:
            h[key] = T.new_id()                                  # came with the project, or by another button
    old_pre = {k: [(n, f, i) for n, f, i, _r in v] for k, v in old_lists(sc).items()}
    R._snapshot()
    new_pre = R._PRE[sc.session_uid]
    for _kind, _i, _ref, h, key in pool:                         # the undo
        if key in h and rnd.random() < 0.6:
            del h[key]
    was = {}
    for lst in (sc.fresing.lead_motions, sc.fresing.animations, sc.fresing.shots, sc.fresing.groups):
        for x in lst:
            if rnd.random() < 0.25:
                was[x] = x.name
                x.name = x.name + " u"
    try:
        after = ids(sc)
        n_old = old_restore(sc, old_pre)
        want = ids(sc)
        put_ids(sc, after)
        R._PRE[sc.session_uid] = new_pre
        n_new = R.restore(sc)
        assert ids(sc) == want and n_new == n_old
        assert n_new > 0
    finally:
        for x, name in was.items():
            x.name = name


# --- what it reads ----------------------------------------------------------------------------------------------------

def test_an_undo_that_loses_nothing_reads_no_content(crane, monkeypatch):
    sc = crane
    put_ids(sc, {k: "" for k in ids(sc)})
    R.REMEMBER.clear()
    R.give_all(sc)
    asked = []
    real = R._fp
    monkeypatch.setattr(R, "_fp", lambda item, depth=0: (asked.append(item) if not depth else None) or real(item, depth))
    n_items = sum(len(v) for v in R._lists(sc, lambda *_a: False).values())
    R._snapshot()
    with_id = sum(1 for (kind, _i), v in ids(sc).items() if v and kind in R.LIST_KINDS)
    assert 0 < len(asked) <= with_id < n_items                   # only what has an id to lose
    asked.clear()
    assert R.restore(sc) == 0
    assert not [x for x in asked if R._read(x, R.FR_ID)]


def test_objects_are_found_by_their_session_id_without_a_walk(crane):
    sc = crane
    some = [o for o in sc.objects][::5]
    got = R._by_session({o.session_uid for o in some} | {2 ** 31 + 5, 0})
    assert got == {o.session_uid: o for o in some}
    assert R._by_session(set()) == {}
