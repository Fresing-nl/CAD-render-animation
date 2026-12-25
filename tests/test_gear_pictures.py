"""Task 0544 (Lifting G2p): the gear pictures – what a picture shows (keys), the drawing, PNG, the cache (hit / miss, a
changed shapes version, a folder that cannot be written), your own item by its model's content hash, a group's picture.

The core part needs no Blender; the cache part uses Blender as a Python module (its drawing falls back to NumPy where
there is no graphics context, as on GitHub's runners)."""

import json
import os
import time

import numpy as np
import pytest

from fresing_render.core import lifting_pictures as LP


# ---------------------------------------------------------------------------------------------------------------------
# keys: every look-changing setting, same key -> same picture

def test_every_built_in_picture_has_its_own_key():
    keys = [LP.key_of(k, n) for k, n in LP.all_nodes()]
    assert len(keys) == len(set(keys)) == 49          # task 0604b: + 8 web sling colours + 2 "Round a part" hitches; 0858g: + heave unit
    from fresing_render.core import lifting_set as LS
    assert {k for k, _ in LP.all_nodes()} == set(LS.KINDS)            # every kind has a picture


@pytest.mark.parametrize("kind, a, b", [
    ("shackle", {"style": "bow"}, {"style": "d"}),
    ("shackle", {"pin": "safety"}, {"pin": "screw"}),
    ("hook", {"style": "clevis_self_locking"}, {"style": "eye_latch"}),
    ("hoist", {"ref": "builtin:CH-2"}, {"ref": "builtin:LH-3"}),
    ("spreader", {"bottom": [[-1, 0, 0], [1, 0, 0]]}, {"bottom": [[x, 0, 0] for x in (-1, -0.3, 0.3, 1)]}),
    ("spreader", {"bottom": [[-1, -0.6, 0], [1, -0.6, 0], [1, 0.6, 0], [-1, 0.6, 0]]},
     {"bottom": [[x, 0, 0] for x in (-1, -0.3, 0.3, 1)]}),
    ("round_sling", {"wll": 1}, {"wll": 2}),
    ("lift_point", {"style": "padeye"}, {"style": "eye_bolt"}),
    ("lift_point", {"ref": "builtin:EB-M20"}, {"ref": "builtin:SP-M20"}),
    ("group", {"legs": 2}, {"legs": 4}),
])
def test_a_look_setting_changes_the_key(kind, a, b):
    assert LP.key_of(kind, a) != LP.key_of(kind, b)


@pytest.mark.parametrize("kind, a, b", [
    ("shackle", {"wll": 2.0, "style": "bow"}, {"wll": 17.0, "style": "bow"}),       # size: one picture
    ("chain", {"diameter": 8, "length": 2}, {"diameter": 13, "length": 4, "grade": 10}),
    ("quad_set", {"ref": "builtin:QS8-10"}, {}),
    ("round_sling", {"wll": 2.0}, {"wll": 2.5}),                                       # same EN 1492-2 colour
    ("hook", {"ref": "builtin:HK8S-10"}, {"style": "clevis_self_locking"}),            # the item's style
])
def test_what_does_not_change_the_look_keeps_the_key(kind, a, b):
    assert LP.key_of(kind, a) == LP.key_of(kind, b)


def test_round_sling_colours_en_1492_2():
    assert [LP.sling_colour(w) for w in (1, 2, 3, 4, 5, 6, 8, 10, 12, 50)] == [
        "violet", "green", "yellow", "grey", "red", "brown", "blue", "orange", "orange", "orange"]
    assert LP.sling_colour(0.5) == "violet" and LP.sling_colour(7) == "brown"
    from fresing_render.core import lifting_gear as LG
    assert tuple(LP.SLING_NAMES) == tuple(LG.ROUND_COLOURS)              # one table in the app


def test_only_the_textile_slings_have_a_colour():
    """Steel is grey; a round or web sling has its EN 1492 colour; "Round a part" is a green sling round a grey part
    (task 0604b)."""
    for kind, node in LP.all_nodes():
        parts = LP.parts_of(kind, node)
        for i, (_, rgb) in enumerate(parts):
            spread = max(rgb) - min(rgb)
            if kind == "round_part":
                coloured = i == 1
            else:
                coloured = kind in ("round_sling", "web_sling") and LP.look(kind, node)["colour"] != "grey"
            assert (spread > 0.1) == coloured, kind


def test_web_sling_and_round_part_pictures_are_0603s_slings():
    """Task 0604b: both pictures are drawn from the app's own sling round a part (0602's wrap, 0603's shapes)."""
    from fresing_render.core import lifting_shapes as SH
    assert LP.SHAPES_VERSION >= 3
    web = LP.parts_of("web_sling", {"wll": 3.0})
    assert len(web) == 1 and web[0][1] == LP.SLING_RGB["yellow"] and web[0][0].triangles > 200
    assert "fr_sling" in web[0][0].attrs                  # 0603's textile mesh, with its look's data
    for hitch in ("choke", "basket"):
        (pipe, grey), (sling, green) = LP.parts_of("round_part", {"hitch": hitch})
        assert grey == LP.PART_GREY and green == LP.SLING_RGB["green"]
        r = np.hypot(sling.verts[:, 1], sling.verts[:, 2])
        near = sling.verts[:, 0] ** 2 < 0.3 ** 2
        assert r[near].min() > 0.15 - 0.002                # round the pipe, not through it
        assert pipe.triangles > 0 and isinstance(sling, SH.Mesh)
    assert LP.key_of("round_part", {"hitch": "basket", "pads": True}) == "round_part/hitch=basket"
    assert LP.key_of("round_part", {}) == "round_part/hitch=choke"
    assert LP.key_of("web_sling", {"wll": 2.0}) == "web_sling/colour=green"


def test_inline_numbers_win_over_the_item():
    assert LP.look("hook", {"ref": "builtin:HK8S-10", "style": "eye_latch"})["style"] == "eye"
    assert LP.look("lift_point", {"ref": "missing:item"})["style"] == "padeye"     # unreadable item: the kind's


def test_group_legs_from_its_graph():
    from fresing_render.core import lifting_set as LS
    g = LS.template("2 legs")
    assert LP.look("group", {"graph": g})["legs"] == 2
    assert LP.look("group", {"graph": json.loads(g.to_json())})["legs"] == 2


def test_file_names_are_safe():
    for k, n in LP.all_nodes():
        name = LP.file_name(LP.key_of(k, n), 128)
        assert name.endswith("_128.png") and all(c.isalnum() or c in "_-." for c in name)
    assert LP.file_name("own/0123456789abcdef", 256) == "own__0123456789abcdef_256.png"


# ---------------------------------------------------------------------------------------------------------------------
# drawing and PNG

def _drawn(kind, node, W=256):
    pos, col = LP.shade(LP.parts_of(kind, node), LP.VIEW.get(kind, LP.DEFAULT_VIEW))
    return LP.sizes_from(LP.raster(pos, col, W), sizes=(64, 128), ss=2)


def test_a_picture_is_the_piece_on_a_transparent_ground_with_a_dark_rim():
    p = _drawn("shackle", {"style": "bow"})[128]
    assert p.shape == (128, 128, 4) and p.dtype == np.float32
    a = p[..., 3]
    assert a[0, 0] == 0 and a[-1, -1] == 0                               # corners transparent
    assert 0.08 < (a > 0.5).mean() < 0.7                                 # the piece fills a good part
    edge = (a > 0.2) & (a < 0.95)
    assert p[..., :3][edge].mean() < p[..., :3][a > 0.99].mean()        # a darker rim round the shape
    assert np.isfinite(p).all()


def test_sizes_from_one_drawing():
    pics = _drawn("hook", {})
    assert pics[64].shape == (64, 64, 4) and pics[128].shape == (128, 128, 4)


def test_png_round_trip_and_size():
    p = _drawn("master_link", {})[128]
    data = LP.png_bytes(p)
    back = LP.png_read(data)
    assert back.shape == p.shape
    assert np.abs(back - np.clip(p, 0, 1)).max() <= 0.5 / 255 + 1e-6
    assert len(data) < 20000                                             # ~5 KB a picture (study 0503)
    assert b"gAMA" not in data and b"sRGB" not in data                   # numbers, no colour chunks


def test_png_read_refuses_other_files():
    with pytest.raises(ValueError):
        LP.png_read(b"not a png at all")


def test_stand_in():
    s = LP.stand_in(128)
    assert s.shape == (128, 128, 4) and 0 < s[..., 3].max() <= 0.6 and s[64, 64, 3] == 0


# ---------------------------------------------------------------------------------------------------------------------
# your own item: the model's content hash, its mesh from the reader's cache

def test_own_hash_follows_the_content(tmp_path):
    f = tmp_path / "frame.obj"
    f.write_text("v 0 0 0\n")
    h1 = LP.own_hash(str(f))
    assert LP.own_hash(str(f)) == h1 and len(h1) == 16
    time.sleep(0.01)
    f.write_text("v 0 0 1\n")
    os.utime(f, ns=(time.time_ns() + 10 ** 9, time.time_ns() + 10 ** 9))
    assert LP.own_hash(str(f)) != h1
    assert LP.key_of("spreader", {}, model_hash=h1) == "own/" + h1


def test_mesh_from_cache_places_the_parts(tmp_path):
    M = np.eye(4)
    M[:3, 3] = (1.0, 0.0, 0.0)
    tree = {"nodes": [{"kind": "assembly", "parent": -1, "matrix": np.eye(4).ravel().tolist()},
                      {"kind": "part", "parent": 0, "mesh": 0, "matrix": M.ravel().tolist()},
                      {"kind": "part", "parent": 0, "mesh": 0, "matrix": None}]}
    (tmp_path / "tree.json").write_text(json.dumps(tree))
    np.savez(tmp_path / "meshes.npz", p0=np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], np.float32),
             t0=np.array([[0, 1, 2]], np.int32))
    m = LP.mesh_from_cache(str(tmp_path))
    assert m.triangles == 2 and m.verts[:, 0].max() == pytest.approx(2.0)


def test_no_blender_in_the_picture_core():
    import ast
    src = open(LP.__file__, encoding="utf-8").read()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            assert not any(n.split(".")[0] in ("bpy", "gpu", "mathutils") for n in names)


# ---------------------------------------------------------------------------------------------------------------------
# the cache (Blender as a module)

@pytest.fixture
def GP(tmp_path, monkeypatch):
    pytest.importorskip("bpy")
    from fresing_render.blender import gear_pictures as GP
    monkeypatch.setattr(GP, "FOLDER_OVERRIDE", [str(tmp_path / "gear_pictures")])
    GP.forget()
    yield GP
    GP.forget()


def _count_draws(GP, monkeypatch):
    n = [0]
    real = GP.draw

    def counted(*a, **k):
        n[0] += 1
        return real(*a, **k)
    monkeypatch.setattr(GP, "draw", counted)
    return n


def test_cache_miss_then_hit(GP, monkeypatch, tmp_path):
    draws = _count_draws(GP, monkeypatch)
    node = {"style": "d", "pin": "screw"}
    assert not GP.ready("shackle", node)
    k = GP.make_now("shackle", node)
    assert draws[0] == 1
    d = tmp_path / "gear_pictures" / f"v{LP.SHAPES_VERSION}"
    for s in LP.SIZES:
        assert (d / LP.file_name(k, s)).is_file()
    GP.forget(memory_only=True)                                          # a new session: only the disk
    assert GP.ready("shackle", node)
    img = GP.image("shackle", node, 256)
    assert img.shape == (256, 256, 4) and draws[0] == 1                  # read, not drawn again
    assert GP.image("shackle", {"style": "d", "pin": "screw", "wll": 17}, 128) is not None   # same key
    assert draws[0] == 1


def test_nothing_blocks_a_picture_is_queued(GP, monkeypatch):
    draws = _count_draws(GP, monkeypatch)
    assert GP.image("swivel", {}) is None                                # not made yet: queued, nothing drawn
    assert draws[0] == 0
    GP.texture("hook", {"style": "eye_latch"})                           # the stand-in meanwhile
    GP.icon_id("round_sling", {"wll": 5})
    assert draws[0] == 0 and len(GP._S["queue"]) == 3
    GP.work_all()
    assert draws[0] == 3 and not GP._S["queue"]
    assert GP.ready("swivel", {}) and GP.ready("round_sling", {"wll": 5.4})


def test_a_new_shapes_version_makes_pictures_again(GP, monkeypatch, tmp_path):
    GP.make_now("chain", {})
    old = tmp_path / "gear_pictures" / f"v{LP.SHAPES_VERSION}"
    assert old.is_dir()
    monkeypatch.setattr(LP, "SHAPES_VERSION", LP.SHAPES_VERSION + 1)
    GP.forget()
    draws = _count_draws(GP, monkeypatch)
    assert not GP.ready("chain", {})
    GP.make_now("chain", {})
    assert draws[0] == 1
    assert old.exists() and (tmp_path / "gear_pictures" / f"v{LP.SHAPES_VERSION}").is_dir()   # used lately: kept


def test_a_folder_that_cannot_be_written_keeps_them_in_memory(GP, monkeypatch, capsys, tmp_path):
    blocker = tmp_path / "a file"
    blocker.write_text("x")
    monkeypatch.setattr(GP, "FOLDER_OVERRIDE", [str(blocker / "sub")])  # a folder under a file: cannot be made
    GP.forget()
    k = GP.make_now("master_link", {})
    assert GP.folder() is None and GP.ready("master_link", {})
    assert GP.image("master_link", {}, 128) is not None
    out = capsys.readouterr().out
    assert out.count("memory only") == 1 and "Traceback" not in out
    assert k == "master_link"


def test_a_broken_png_is_made_again(GP, monkeypatch, tmp_path):
    k = GP.make_now("quad_set", {})
    p = tmp_path / "gear_pictures" / f"v{LP.SHAPES_VERSION}" / LP.file_name(k, 128)
    p.write_bytes(b"broken")
    GP.forget(memory_only=True)
    assert not GP.ready("quad_set", {})


def test_a_group_has_its_own_picture(GP):
    k = GP.make_now("group", {"legs": 4})
    assert k == "group/legs=4"
    a = GP.image("group", {"legs": 4}, 128)
    b = GP.image("group", {"legs": 1}, 128, wait=True)
    assert a is not None and b is not None and np.abs(a - b).max() > 0.2


def _own_item(tmp_path, z=1.0):
    """An own spreader item whose model is an OBJ (the mesh reader reads it, as an import would)."""
    folder = tmp_path / "Lifting equipment" / "Frame"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "Frame.json").write_text(json.dumps({
        "format": "fresing-lifting-equipment", "format_version": "1.1", "kind": "spreader", "name": "Frame",
        "units": {"mass": "kg", "length": "m"}, "mass": 100.0, "wll": 5.0,
        "rigging": {"bottom": [[-1, -0.5, 0], [1, -0.5, 0], [1, 0.5, 0], [-1, 0.5, 0]]}}))
    (folder / "Frame.obj").write_text(
        "v -1 -0.5 0\nv 1 -0.5 0\nv 1 0.5 0\nv -1 0.5 0\n"
        f"v -1 -0.5 {z}\nv 1 -0.5 {z}\nv 1 0.5 {z}\nv -1 0.5 {z}\n"
        "f 1 2 3 4\nf 5 8 7 6\nf 1 5 6 2\nf 2 6 7 3\nf 3 7 8 4\nf 4 8 5 1\n")
    return str(folder / "Frame.json"), str(folder / "Frame.obj")


def test_own_item_by_its_models_content(GP, tmp_path):
    from fresing_render.core import lifting_library as LL
    path, model = _own_item(tmp_path)
    item = LL.read_item(path)
    assert item.model == model
    node = {"kind": "spreader", "ref": path}
    k = GP.key("spreader", node)
    assert k == "own/" + LP.own_hash(model) and GP.key("spreader", {}, item=item) == k
    assert GP.image("spreader", node) is None                            # being read: the kind's picture shows
    assert GP._want("spreader", node, None).startswith("spreader/") or GP._want("spreader", node, None) == ""
    GP.work_all(timeout=120)
    assert GP.ready("spreader", node), GP._S["failed"]
    own = GP.image("spreader", node, 128)
    kind_pic = GP.image("spreader", {"bottom": item.data["rigging"]["bottom"]}, 128, wait=True)
    assert np.abs(own - kind_pic).max() > 0.2                            # drawn from the model, not the kind
    time.sleep(0.01)
    _own_item(tmp_path, z=0.2)                                           # the model changed: a new picture
    os.utime(model, ns=(time.time_ns() + 10 ** 9, time.time_ns() + 10 ** 9))
    assert GP.key("spreader", node) != k


def test_own_item_that_cannot_be_read_keeps_the_kinds_picture(GP, tmp_path, capsys):
    path, model = _own_item(tmp_path)
    with open(model, "w") as fh:
        fh.write("this is no model\n")
    node = {"kind": "spreader", "ref": path}
    GP.icon_id("spreader", node)
    GP.work_all(timeout=120)
    assert not GP.ready("spreader", node)
    assert GP._want("spreader", node, None).startswith("spreader/")      # the kind's own picture stands in
    assert "Traceback" not in capsys.readouterr().out


# ---------------------------------------------------------------------------------------------------------------------
# task 0551f: the review's four findings

def test_the_timer_survives_file_open(GP):
    """1: Blender drops a non-persistent timer at File > Open; the flag must not be trusted."""
    import bpy
    GP.image("swivel", {})
    assert bpy.app.timers.is_registered(GP._work)
    bpy.app.timers.unregister(GP._work)                                  # what a File > Open does to a plain timer
    GP._S["queue"].clear()
    assert GP._S["timer"] is True
    assert GP.image("hook", {"style": "eye_latch"}) is None
    assert bpy.app.timers.is_registered(GP._work)                        # started again though the flag said True
    GP.work_all()
    assert GP.ready("hook", {"style": "eye_latch"})
    GP.image("chain", {})
    assert bpy.app.timers.is_registered(GP._work)
    bpy.app.timers.unregister(GP._work)


def test_a_fixed_model_is_read_again(GP, tmp_path):
    """2: a failed own model is remembered by path + stamp; a fixed file (and forget()) tries again."""
    path, model = _own_item(tmp_path)
    good = open(model).read()
    with open(model, "w") as fh:
        fh.write("this is no model\n")
    node = {"kind": "spreader", "ref": path}
    GP.icon_id("spreader", node)
    GP.work_all(timeout=120)
    assert GP._S["own_failed"]
    GP.forget(memory_only=True)
    assert not GP._S["own_failed"]
    GP.icon_id("spreader", node)
    GP.work_all(timeout=120)
    assert GP._S["own_failed"]
    time.sleep(0.02)
    with open(model, "w") as fh:
        fh.write(good + "\n")                                            # fixed: another size and stamp
    GP._S["failed"].clear()
    GP.icon_id("spreader", node)
    GP.work_all(timeout=120)
    assert GP.ready("spreader", node), GP._S["failed"]


def test_an_odd_eyed_frame_is_drawn_with_that_many_eyes():
    """3: the frame has exactly n eyes (odd n: the extra one in the front row); even n as before."""
    from fresing_render.core import lifting_shapes as S
    for n in (2, 3, 4, 5, 6):
        b = [[x, -0.6 if i % 2 else 0.6, 0] for i, x in enumerate(np.linspace(-1, 1, n))]
        look = LP.look("spreader", {"bottom": b})
        assert look["eyes"] == n and look["frame"]
    seen = []
    real = S.spreader
    S.spreader = lambda bottom, *a, **k: (seen.append(len(bottom)), real(bottom, *a, **k))[1]
    try:
        for n in (2, 3, 4, 5, 6):
            b = [[x, -0.6 if i % 2 else 0.6, 0] for i, x in enumerate(np.linspace(-1, 1, n))]
            LP.parts_of("spreader", {"bottom": b})
    finally:
        S.spreader = real
    assert seen == [2, 3, 4, 5, 6]


def test_old_version_folders_go_only_when_unused_and_never_newer(GP, monkeypatch, tmp_path):
    """4: two installs with other SHAPES_VERSIONs share the folder and must not delete each other's pictures."""
    base = tmp_path / "gear_pictures"
    cur = LP.SHAPES_VERSION
    newer, lately, stale = base / f"v{cur + 5}", base / f"v{cur - 1}", base / f"v{cur - 2}"
    for d in (newer, lately, stale):
        d.mkdir(parents=True)
        (d / "x_128.png").write_bytes(b"x")
    old = time.time() - 40 * 86400
    os.utime(stale, (old, old))
    (stale / ".used").write_bytes(b"x")
    os.utime(stale / ".used", (old, old))
    GP.forget()
    assert GP.folder()
    assert newer.exists() and lately.exists() and not stale.exists()
    assert (base / f"v{cur}" / ".used").is_file()


def test_an_edit_of_the_same_size_with_its_time_put_back_gets_another_key(tmp_path):
    """Task 0690 (0667 gear 0551f #2): copy tools that keep times must not keep the old picture."""
    import os
    from fresing_render.core import lifting_pictures as LP
    f = tmp_path / "gear.stp"
    f.write_bytes(b"A" * 10000 + b"B" * 10000)
    st = os.stat(f)
    first = LP.own_hash(str(f))
    f.write_bytes(b"A" * 10000 + b"C" * 10000)
    os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns))
    assert os.stat(f).st_size == st.st_size and os.stat(f).st_mtime_ns == st.st_mtime_ns
    assert LP.own_hash(str(f)) != first
